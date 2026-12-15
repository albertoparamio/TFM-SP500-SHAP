from copy import deepcopy
from datetime import date
from math import sqrt
from unittest.mock import Mock

import pytest

from tfm_datasets.application.runner import MotorTFMRunner
from tfm_datasets.modules.m04_datasets.builder import SupervisedDatasetBuilder
from tfm_datasets.modules.m04_datasets.interval_builder import IntervalDatasetBuilder
from tfm_datasets.modules.m04_datasets.exporter import IntervalDatasetExporter


@pytest.fixture
def series():
    dates = [date.fromisoformat(d) for d in (
        '1993-01-29', '1993-02-01', '1993-02-02', '1993-02-03',
        '1993-02-04', '1993-02-05', '1993-02-08', '1993-02-09',
        '1993-02-10', '1993-02-11', '1993-02-12')]
    return ([{'date': d, 'feature_value': 0.2} for d in dates],
            [{'date': d, 'adjusted_close': 100.0+i} for i, d in enumerate(dates)])


def test_initial_null_preserves_intervals_and_ewma(series, tmp_path):
    predictors, prices = series
    original = deepcopy(series)
    builder = SupervisedDatasetBuilder()
    daily = builder.build_daily_dataset(predictors, prices)
    enriched = builder.add_ewma_volatility(daily, prices)
    rows = enriched['observations']
    assert rows[0]['return'] is None
    assert rows[0]['ewma_volatility'] is None
    assert rows[1]['return'] == pytest.approx(0.01)
    assert rows[1]['ewma_volatility'] == pytest.approx(0.01)
    assert rows[2]['ewma_volatility'] == pytest.approx(
        sqrt(0.94 * 0.01**2 + 0.06 * (102/101-1)**2))
    assert series == original
    assert 'ewma_volatility' not in daily['observations'][0]
    intervals = IntervalDatasetBuilder().build_intervals(rows, 5, 7)
    assert len(intervals) == 2
    assert intervals[0]['fecha_inicio'] == predictors[0]['date']
    assert intervals[0]['fecha_fin'] == intervals[1]['fecha_inicio'] == predictors[5]['date']
    assert intervals[0]['retorno_intervalo'] == pytest.approx(0.05)
    assert intervals[0]['objetivo_y'] is None
    assert intervals[0]['estado_objetivo'] == 'NO_CALCULABLE'
    assert intervals[0]['motivos_incidencia'] == ['VOLATILIDAD_INICIO_INVALIDA']
    assert intervals[1]['estado_objetivo'] == 'VALIDO'
    assert intervals[1]['estado_datos'] == 'VALIDO'
    path = IntervalDatasetExporter().export(intervals, 7, 'RET_VIX_20', 'SPY', '^GSPC', 5, 'test', tmp_path)
    import csv
    with path.open() as handle:
        exported = list(csv.DictReader(handle))
    assert len(exported) == 2
    assert exported[0]['y_SPY_H5'] == ''
    assert exported[1]['y_SPY_H5'] != ''


def test_predictors_after_first_price_keep_calculable_returns(series):
    predictors, prices = series
    builder = SupervisedDatasetBuilder()
    daily = builder.build_daily_dataset(predictors[1:], prices)
    rows = builder.add_ewma_volatility(daily, prices)['observations']
    assert all(row['return'] is not None and row['ewma_volatility'] is not None for row in rows)


def test_missing_price_still_fails(series):
    predictors, prices = series
    with pytest.raises(ValueError, match='no existe precio ajustado'):
        SupervisedDatasetBuilder().build_daily_dataset(predictors, prices[:4]+prices[5:])


@pytest.mark.parametrize('value', [0, -1, float('nan'), float('inf')])
def test_invalid_price_still_fails(series, value):
    predictors, prices = series
    prices[0]['adjusted_close'] = value
    with pytest.raises(ValueError, match='precio ajustado no válido'):
        SupervisedDatasetBuilder().build_daily_dataset(predictors, prices)


def test_missing_ewma_only_allowed_at_first_price(series):
    predictors, prices = series
    builder = SupervisedDatasetBuilder()
    daily = builder.build_daily_dataset(predictors, prices)
    daily['observations'][2]['date'] = date(1993, 2, 6)
    with pytest.raises(ValueError, match='volatilidad EWMA no disponible'):
        builder.add_ewma_volatility(daily, prices)


def test_duplicate_prices_still_fail_for_ewma(series):
    predictors, prices = series
    builder = SupervisedDatasetBuilder()
    daily = builder.build_daily_dataset(predictors, prices)
    with pytest.raises(ValueError, match='fecha de precio duplicada'):
        builder.add_ewma_volatility(daily, prices + [prices[0]])


@pytest.mark.parametrize("has_previous_price", [False, True])
def test_runner_preserves_history_and_handles_initial_null(series, tmp_path, has_previous_price):
    predictors, prices = series
    history = list(prices)
    if has_previous_price:
        history.insert(0, {"date": date(1993, 1, 28), "adjusted_close": 99.0})
    history.append({"date": date(1993, 2, 15), "adjusted_close": 1000.0})
    runner = MotorTFMRunner()
    runner.database.connect = Mock(side_effect=AssertionError('Database access forbidden'))
    runner.validate_selection = Mock(return_value={
        'feature': {'feature_id': 7, 'code': 'RET_VIX_20', 'parameters': {}},
        'instrument': {'instrument_id': 15, 'ticker': '^GSPC'}})
    runner.validate_reference_instrument = Mock(return_value={'instrument_id': 1, 'ticker': 'SPY'})
    runner.extract_feature = Mock(return_value=predictors)
    runner.extract_prices = Mock(return_value=history)
    from datetime import timedelta
    from tfm_datasets.infrastructure.configuration.temporal_anchor import TemporalAnchorStore
    first, last = predictors[0]['date'], predictors[-1]['date']
    calendar = [{'date': first + timedelta(days=i),
                 'status': 'OPEN' if (first + timedelta(days=i)).weekday() < 5 else 'CLOSED'}
                for i in range((last - first).days + 1)]
    runner.extract_calendar = Mock(return_value=calendar)
    runner.temporal_anchor_store = TemporalAnchorStore(tmp_path / 'anchor.json')
    runner.register_data_provenance = Mock(return_value={'chapters': {'m02_data_access': {}}, 'execution': {}})
    runner.save_execution_record = Mock()
    for name in ('validate_structure', 'validate_values', 'validate_temporal_coverage', 'validate_instrument_coherence'):
        setattr(runner.validator, name, Mock(return_value={'valid': True, 'errors': []}))
    runner.validator.consolidate_validations = Mock(return_value={
        'valid': True, 'status': 'VALID', 'total_errors': 0, 'authorized_next_module': 'M04'})
    runner.interval_exporter.export = Mock(return_value=tmp_path / 'unused.csv')
    result = runner.run(7, 15, 1, predictors[0]['date'], predictors[-1]['date'], 5)
    assert runner.validator.validate_structure.call_args.args[1] is history
    assert runner.validator.validate_temporal_coverage.call_args.args[1] is history
    assert result['price_observations'] == len(history)
    assert result['m04_2_daily_observations'] == 11
    assert result['m04_3_interval_count'] == 2
    assert result['m04_3_valid_targets'] == (2 if has_previous_price else 1)
    actual = runner.interval_exporter.export.call_args.kwargs['interval_rows']
    builder = SupervisedDatasetBuilder()
    expected = IntervalDatasetBuilder().build_intervals(
        builder.add_ewma_volatility(builder.build_daily_dataset(predictors, history), history)['observations'], 5, 7)
    assert actual == expected
    runner.database.connect.assert_not_called()


def test_momentum_warmup_preserves_historical_ewma():
    from datetime import timedelta
    prices = [{'date': date(1988, 1, 4) + timedelta(days=i),
               'adjusted_close': 100 + i + (i % 3)} for i in range(41)]
    predictors = [{'date': row['date'], 'feature_value': 0.2}
                  for row in prices[25:]]
    builder = SupervisedDatasetBuilder()
    rows = builder.add_ewma_volatility(
        builder.build_daily_dataset(predictors, prices), prices)['observations']
    variance = None
    expected = {}
    for previous, current in zip(prices, prices[1:]):
        ret = current['adjusted_close'] / previous['adjusted_close'] - 1
        variance = ret**2 if variance is None else 0.94*variance + (1-0.94)*ret**2
        expected[current['date']] = (ret, sqrt(variance))
    for row in rows:
        ret, sigma = expected[row['date']]
        assert row['return'] == ret
        assert row['ewma_volatility'] == sigma
    intervals = IntervalDatasetBuilder().build_intervals(rows, 5, 21)
    assert len(intervals) == 3
    assert all(row['estado_objetivo'] == 'VALIDO' for row in intervals)

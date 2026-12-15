"""Calendarios sintéticos: no pretenden certificar festivos históricos NYSE."""
from datetime import date, timedelta
import csv
import json
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from tfm_datasets.domain.entities.temporal import TemporalConfiguration
from tfm_datasets.modules.m04_datasets.temporal_grid import MasterTemporalGridBuilder
from tfm_datasets.modules.m04_datasets.interval_builder import IntervalDatasetBuilder
from tfm_datasets.modules.m04_datasets.builder import SupervisedDatasetBuilder
from tfm_datasets.modules.m04_datasets.exporter import IntervalDatasetExporter
from tfm_datasets.infrastructure.configuration.temporal_anchor import TemporalAnchorStore
from tfm_datasets.cli.app import MotorTFMCLI


def calendar(start=date(2024, 1, 1), end=date(2024, 6, 30), closed=()):
    return [{'date': d, 'status': 'OPEN' if d.weekday() < 5 and d not in closed else 'CLOSED',
             'session_type': 'REGULAR', 'verified': True}
            for d in (start + timedelta(days=i) for i in range((end-start).days+1))]


def build(rows, h=20, criterion=1, value=1):
    return MasterTemporalGridBuilder().build(rows, h, TemporalConfiguration(criterion, value),
                                            next(r['date'] for r in rows if r['status']=='OPEN'))


@pytest.mark.parametrize('criterion,value', [(0,1),(1,0),(1,6),(2,31),(3,366),(4,'15-01'),
    (4,'2-29'),(4,'02-30'),(4,'01/15'),(True,None),(5,None),(1,True),(3,1.0)])
def test_invalid_configuration(criterion, value):
    with pytest.raises(ValueError):
        TemporalConfiguration(criterion, value)


@pytest.mark.parametrize('h', [0,-1,True,2.5])
def test_invalid_h(h):
    with pytest.raises(ValueError):
        build(calendar(), h)


def test_twenty_transitions_always_monday_with_holidays():
    rows = calendar(closed={date(2024,1,8),date(2024,1,17)})
    grid = build(rows)
    sessions = [r['date'] for r in rows if r['status']=='OPEN']
    assert len(grid.intervals) > 2
    assert grid.intervals[0].start == date(2024,1,1)
    assert grid.intervals[0].end == date(2024,1,31)
    assert grid.intervals[1].start == date(2024,2,5)
    for i in grid.intervals:
        assert i.start.isoweekday() == 1
        assert sessions.index(i.end) - sessions.index(i.start) == 20
    assert all(b.start >= a.end for a,b in zip(grid.intervals,grid.intervals[1:]))
    assert grid.metadata['discarded_overlap'] > 0
    assert grid.metadata['discarded_closed'] == 1


def test_template_never_restarts_when_selecting_coverage():
    grid = build(calendar())
    clipped = grid.select(date(2024,1,3),date(2024,5,30))
    assert clipped[0] == grid.intervals[1]
    assert clipped == tuple(i for i in grid.intervals if date(2024,1,3)<=i.start and i.end<=date(2024,5,30))


def test_no_criterion_is_contiguous_with_shared_boundary():
    grid = build(calendar(),5,0,None)
    assert all(a.end == b.start for a,b in zip(grid.intervals,grid.intervals[1:]))


@pytest.mark.parametrize('criterion,value', [(2,30),(3,60),(4,'02-29')])
def test_month_and_year_candidates(criterion,value):
    grid=build(calendar(end=date(2025,6,30)),5,criterion,value)
    assert grid.intervals
    assert all(TemporalConfiguration(criterion,value).matches(i.start) for i in grid.intervals)
    if criterion==4:
        assert [i.start for i in grid.intervals]==[date(2024,2,29)]


def test_persistent_anchor_survives_extended_history(tmp_path):
    store = TemporalAnchorStore(tmp_path/'anchor.json')
    original = calendar()
    anchor = store.resolve(original)
    extended = calendar(date(2023,1,1))
    assert store.resolve(extended)==anchor
    assert MasterTemporalGridBuilder().build(extended,20,TemporalConfiguration(1,1),anchor).intervals == build(original).intervals
    assert json.loads(store.path.read_text())['anchor']=='2024-01-01'


@pytest.mark.parametrize('damage', ['missing','unknown','duplicate','unordered'])
def test_calendar_integrity(damage):
    rows=calendar()
    if damage=='missing': del rows[3]
    if damage=='unknown': rows[3]['status']='UNKNOWN'
    if damage=='duplicate': rows.insert(3,rows[3])
    if damage=='unordered': rows[3],rows[4]=rows[4],rows[3]
    with pytest.raises(ValueError): build(rows)


def test_same_target_values_across_features_and_csv_compatibility(tmp_path):
    cal=calendar()
    prices=[{'date':r['date'],'adjusted_close':100+i+(i%3)} for i,r in enumerate(cal) if r['status']=='OPEN']
    grid=build(cal)
    daily_builder=SupervisedDatasetBuilder()
    results=[]
    for feature_id,offset in [(7,0),(8,13)]:
        predictors=[{'date':p['date'],'feature_value':float(feature_id)} for p in prices[offset:]]
        daily=daily_builder.add_ewma_volatility(daily_builder.build_daily_dataset(predictors,prices),prices)
        chosen=grid.select(predictors[0]['date'],prices[-1]['date'])
        intervals=IntervalDatasetBuilder().build_intervals(daily['observations'],20,feature_id,chosen)
        # Mismo cálculo que el constructor anterior para cada bloque completo.
        for i,row in zip(chosen,intervals):
            block=[r for r in daily['observations'] if i.start<=r['date']<=i.end]
            assert IntervalDatasetBuilder().build_intervals(block,20,feature_id)==[row]
        results.append({(r['fecha_inicio'],r['fecha_fin']):r for r in intervals})
    for key in results[0].keys() & results[1].keys():
        for field in ('retorno_intervalo','volatilidad_diaria_inicio','volatilidad_h_inicio','objetivo_y'):
            assert results[0][key][field]==results[1][key][field]
    output=IntervalDatasetExporter().export(list(results[0].values()),7,'X','SPY','VIX',20,'gridtest',tmp_path)
    with output.open() as handle:
        reader=csv.reader(handle); header=next(reader)
        assert len(header)==13
        assert header[:2]==['fecha_inicio','fecha_fin']
        assert all(len(row)==13 for row in reader)


def test_missing_internal_session_is_error():
    cal=calendar(); grid=build(cal)
    rows=[{'date':r['date'],'feature_value':1.,'adjusted_close':100.,'ewma_volatility':.1}
          for r in cal if r['status']=='OPEN']
    del rows[3]
    with pytest.raises(ValueError,match='integridad'):
        IntervalDatasetBuilder().build_intervals(rows,20,7,grid.intervals)


def test_menu_zero_is_not_exit(monkeypatch):
    cli=MotorTFMCLI()
    monkeypatch.setattr('typer.prompt',lambda *a,**k:'0')
    assert cli._select_temporal()==TemporalConfiguration()


def test_menu_retries_invalid_date(monkeypatch):
    cli=MotorTFMCLI(); answers=iter(['4','02-30','4','02-29'])
    monkeypatch.setattr('typer.prompt',lambda *a,**k:next(answers))
    assert cli._select_temporal()==TemporalConfiguration(4,'02-29')


def test_batch_csv_does_not_prompt(monkeypatch):
    cli=MotorTFMCLI(); execute=Mock(); monkeypatch.setattr(cli,'_execute_batch',execute)
    monkeypatch.setattr('typer.prompt', Mock(side_effect=AssertionError('No interactive input')))
    result=CliRunner().invoke(cli.app,['batch','config.csv'])
    assert result.exit_code==0, result.output
    assert str(execute.call_args.args[0])=='config.csv'


def test_no_complete_interval():
    assert not build(calendar(end=date(2024,1,10))).intervals


def runner_fixture(tmp_path, offset=0):
    from tfm_datasets.application.runner import MotorTFMRunner
    from copy import deepcopy
    cal=calendar(closed={date(2024,1,8),date(2024,1,17)})
    prices=[{'date':r['date'],'adjusted_close':100.+i} for i,r in enumerate(cal) if r['status']=='OPEN']
    observations=[{'date':r['date'],'feature_value':.2} for r in prices[offset:]]
    runner=MotorTFMRunner()
    runner.database.connect=Mock(side_effect=AssertionError('No database access'))
    runner.validate_selection=Mock(return_value={
        'feature':{'feature_id':7,'code':'X','parameters':{}},
        'instrument':{'instrument_id':15,'ticker':'VIX'}})
    runner.validate_reference_instrument=Mock(return_value={'instrument_id':1,'ticker':'SPY'})
    runner.extract_feature=Mock(return_value=observations)
    runner.extract_prices=Mock(return_value=prices)
    runner.extract_calendar=Mock(return_value=cal)
    runner.register_data_provenance=Mock(return_value={'chapters':{'m02_data_access':{}},'execution':{}})
    saved=[]
    runner.save_execution_record=Mock(side_effect=lambda r:saved.append(deepcopy(r)))
    for name in ('validate_structure','validate_values','validate_temporal_coverage','validate_instrument_coherence'):
        setattr(runner.validator,name,Mock(return_value={'valid':True,'errors':[]}))
    runner.validator.consolidate_validations=Mock(return_value={
        'valid':True,'status':'VALID','total_errors':0,'authorized_next_module':'M04'})
    runner.temporal_anchor_store=TemporalAnchorStore(tmp_path/'anchor.json')
    output=tmp_path/'dataset.csv'; output.write_text('test\n')
    runner.interval_exporter.export=Mock(return_value=output)
    return runner, saved


def test_runner_applies_template_before_coverage(tmp_path):
    runner,saved=runner_fixture(tmp_path,offset=12)
    result=runner.run(7,15,1,date(2024,1,1),date(2024,6,30),20,TemporalConfiguration(1,1))
    metadata=result['m04_temporal_grid']
    assert metadata['excluded_outside_coverage']==1
    assert metadata['anchor']=='2024-01-01'
    assert metadata['intervals'][0].startswith('H20:2024-02-05:')
    assert saved[-1]['chapters']['m04_temporal_grid']['status']=='VALID'
    runner.database.connect.assert_not_called()


def test_runner_empty_template_records_failure_and_does_not_export(tmp_path):
    runner,saved=runner_fixture(tmp_path)
    with pytest.raises(ValueError,match='no hay intervalos completos'):
        runner.run(7,15,1,date(2024,1,1),date(2024,1,10),20,TemporalConfiguration(1,1))
    runner.interval_exporter.export.assert_not_called()
    metadata=saved[-1]['chapters']['m04_temporal_grid']
    assert metadata['status']=='INVALID'
    assert 'no hay intervalos completos' in metadata['error']


def test_batch_keeps_csv_and_records_template(tmp_path):
    from tfm_datasets.modules.m04_datasets.batch import BatchExecutor, BatchConfiguration
    runner,_=runner_fixture(tmp_path)
    runner.initialize=Mock(return_value=[{'feature_id':7,'code':'X'}])
    runner.get_available_target_instruments=Mock(return_value=[{'instrument_id':1,'ticker':'SPY'}])
    runner.get_available_instruments=Mock(return_value=[{'instrument_id':15,'ticker':'VIX'}])
    path=tmp_path/'input.csv'
    with path.open('w',newline='') as handle:
        writer=csv.writer(handle); writer.writerow(BatchConfiguration.CSV_HEADERS)
        writer.writerow([7,'X','VIX','SPY','2024-01-01','2024-06-30',20,1,1])
    report=BatchExecutor(runner,path,output_root=tmp_path/'reports').execute()
    assert report.status=='COMPLETED'
    payload=json.loads(report.manifest_path.read_text())
    assert payload['temporal_configuration']['source']=='CSV_ROW'
    assert payload['results'][0]['configuration']['temporal_configuration']=={'criterion':1,'name':'DIASEMANA','value':1}
    assert payload['results'][0]['temporal_grid']['horizon_h']==20
    with report.failed_path.open() as handle:
        assert next(csv.reader(handle))==list(BatchConfiguration.CSV_HEADERS)
    runner.database.connect.assert_not_called()

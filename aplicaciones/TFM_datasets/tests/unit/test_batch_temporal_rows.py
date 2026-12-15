import csv
import json
from unittest.mock import Mock

import pytest

from tfm_datasets.modules.m04_datasets.batch import BatchConfiguration, BatchConfigurationReader, BatchExecutor
from tests.unit.test_temporal_grid import runner_fixture


def raw(criterion='1',value='1'):
    return dict(zip(BatchConfiguration.CSV_HEADERS,
        ['7','X','VIX','SPY','2024-01-01','2024-06-30','5',criterion,value]))


@pytest.mark.parametrize('criterion,value,expected',[
 ('0','',None),('0','0',None),('1','5',5),('2','30',30),('3','365',365),('4','02-29','02-29')])
def test_parse_valid(criterion,value,expected):
    parsed=BatchConfigurationReader('unused').parse_row(raw(criterion,value))
    assert int(parsed.temporal_configuration.criterion)==int(criterion)
    assert parsed.temporal_configuration.value==expected
    assert BatchConfigurationReader('unused').parse_row({k:str(v) for k,v in parsed.to_csv_row().items()})==parsed


@pytest.mark.parametrize('criterion,value',[
 ('-1','1'),('5','1'),('','1'),('0','1'),('1',''),('1','6'),('2','31'),('3','366'),
 ('4','01/15'),('4','1-15'),('4','02-30'),('1','1.5')])
def test_parse_invalid(criterion,value):
    with pytest.raises(ValueError):
        BatchConfigurationReader('unused').parse_row(raw(criterion,value))


@pytest.mark.parametrize('delimiter',[',',';'])
def test_headers_alias_and_delimiters(tmp_path,delimiter):
    p=tmp_path/'input.csv'
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f,delimiter=delimiter)
        writer.writerow([h if h!='N_intervalo' else 'N_Intervalo' for h in BatchConfiguration.CSV_HEADERS])
        writer.writerow(raw('4','01-15').values())
    reader=BatchConfigurationReader(p)
    rows=reader.read()
    assert reader.parse_row(rows[0][1]).temporal_configuration.value=='01-15'


def test_legacy_headers_rejected(tmp_path):
    p=tmp_path/'input.csv'
    p.write_text(','.join(BatchConfiguration.CSV_HEADERS[:7])+'\n')
    with pytest.raises(ValueError,match='nueve encabezados'):
        BatchConfigurationReader(p).read()


def test_mixed_batch_duplicate_and_retry_roundtrip(tmp_path):
    runner,_=runner_fixture(tmp_path)
    runner.initialize=Mock(return_value=[{'feature_id':7,'code':'X'}])
    runner.get_available_target_instruments=Mock(return_value=[{'instrument_id':1,'ticker':'SPY'}])
    runner.get_available_instruments=Mock(return_value=[{'instrument_id':15,'ticker':'VIX'}])
    path=tmp_path/'input.csv'
    configurations=[raw('1','1'),raw('1','2'),raw('1','1'),raw('4','01-15'),raw('1','9'),raw('4','12-25')]
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=BatchConfiguration.CSV_HEADERS)
        writer.writeheader(); writer.writerows(configurations)
    report=BatchExecutor(runner,path,output_root=tmp_path/'reports').execute()
    statuses=[r.status.value for r in report.results]
    assert statuses==['SUCCESS','SUCCESS','DUPLICATE','SUCCESS','INVALID_CONFIGURATION','VALIDATION_FAILED']
    payload=json.loads(report.manifest_path.read_text())
    assert [r['configuration']['temporal_configuration']['value'] for r in payload['results'][:4]]==[1,2,1,'01-15']
    retry=BatchConfigurationReader(report.failed_path).read()
    assert [(r['Intervalo'],r['N_intervalo']) for _,r in retry]==[('1','9'),('4','12-25')]
    with report.results_path.open() as f:
        rows=list(csv.DictReader(f))
    assert rows[3]['N_intervalo']=='01-15'
    runner.database.connect.assert_not_called()

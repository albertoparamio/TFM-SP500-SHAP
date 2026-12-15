"""Coherencia de los recursos reales; sin conexiones a PostgreSQL."""

import re
from pathlib import Path

from tfm_total.bootstrap import DatabaseBootstrap
from tfm_total.config import Credentials


def test_manifest_matches_reviewed_schema():
    resources = Path(__file__).resolve().parents[1] / 'resources'
    manifest = DatabaseBootstrap(
        Credentials({'DB_NAME': 'test_resources'}), 'test_resources', resources
    ).assets()
    tables = set(re.findall(r'^CREATE TABLE (\w+)\.(\w+)\s*\(',
                            (resources / 'schema.sql').read_text(), re.M))
    assert {(t['schema'], t['table']) for t in manifest['tables']} == tables
    assert len(tables) == 68
    assert ('clean', 'control_etl_interpolations') not in tables
    assert {('clean', 'etl_manifests'), ('clean', 'etl_rule_details')} <= tables

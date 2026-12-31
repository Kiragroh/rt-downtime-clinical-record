import pytest

from bcm_record.sql_loader import (QUERY_FILES, SQL_DIR, ReadOnlyViolation, assert_read_only,
                                   load_query, placeholder_count)


@pytest.mark.parametrize("key", sorted(QUERY_FILES))
def test_every_sql_file_is_a_single_read_only_select(key):
    sql = load_query(key)  # raises ReadOnlyViolation otherwise
    assert placeholder_count(sql) >= 1, "queries must be parameterised"


def test_all_sql_files_are_registered():
    on_disk = {p.name for p in SQL_DIR.glob("*.sql")}
    assert on_disk == set(QUERY_FILES.values())


@pytest.mark.parametrize("bad", [
    "UPDATE DWH.DimPatient SET PatientNotes = '' WHERE DimPatientID = ?",
    "SELECT 1; DELETE FROM x",
    "SELECT * INTO #tmp FROM DWH.DimPatient",
    "EXEC sp_who",
    "WITH a AS (SELECT 1 AS x) MERGE INTO t USING a ON 1=0 WHEN NOT MATCHED THEN INSERT VALUES (1);",
])
def test_write_statements_are_refused(bad):
    with pytest.raises(ReadOnlyViolation):
        assert_read_only(bad)


def test_keywords_inside_comments_and_strings_are_ignored():
    assert_read_only("-- DELETE in a comment\nSELECT 'UPDATE' AS x FROM t WHERE a = ?")

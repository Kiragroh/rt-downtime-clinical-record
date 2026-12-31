-- 00 Resolve patient
-- Purpose : map the patient identifier used at the treating site (DimPatient.PatientId)
--           to the internal data-warehouse key (DimPatientID) used by all other queries.
-- Params  : ? = PatientId (string)
-- Access  : read-only SELECT on the ARIA data warehouse (schema DWH).
-- Note    : table and column names follow one ARIA data-warehouse version and must be
--           validated locally before use.
SELECT
    dp.DimPatientID,
    dp.PatientId
FROM DWH.DimPatient dp
WHERE dp.PatientId = ?
  AND dp.DimPatientID <> 0;

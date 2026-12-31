-- Section 7  Additional information: performance status
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : DimDateID_AssessmentDate is an integer date key (yyyymmdd).
SELECT
    ps.DimDateID_AssessmentDate,
    ps.ClassificationSchemeName,
    ps.ClassificationValue,
    ps.PerformanceStatusDescription
FROM DWH.DimPatientPerformanceStatus ps
WHERE ps.DimPatientID = ?
  AND ps.ValidEntryIndicator = 'Y'
ORDER BY ps.DimDateID_AssessmentDate DESC;

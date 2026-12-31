-- Section 7  Additional information: recorded toxicity (e.g. CTCAE)
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
SELECT
    tx.AssessmentDateTime,
    tx.ToxicityAssessmentType,
    tx.ToxicityComponentName,
    tx.ToxicityGrade
FROM DWH.FactPatientToxicity tx
WHERE tx.DimPatientID = ?
  AND tx.ValidEntryIndicator = 'Y'
ORDER BY tx.AssessmentDateTime DESC, tx.ToxicityComponentName;

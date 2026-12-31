-- Section 9  Completed treatment sessions
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : One row per plan, fraction number and treatment day. The renderer derives the
--           nominal dose per fraction from section 4 (planned dose / planned fractions);
--           it does not sum field doses.
SELECT
    CAST(fth.TreatmentRecordDateTime AS DATE) AS TreatmentDate,
    pl.PlanSetupId,
    fth.FractionNumber
FROM DWH.FactTreatmentHistory fth
JOIN DWH.DimPlan pl ON pl.DimPlanID = fth.DimPlanID
WHERE fth.DimPatientID = ?
  AND fth.FractionNumber IS NOT NULL
GROUP BY CAST(fth.TreatmentRecordDateTime AS DATE), pl.PlanSetupId, fth.FractionNumber
ORDER BY TreatmentDate DESC, fth.FractionNumber DESC;

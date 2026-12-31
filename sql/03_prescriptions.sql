-- Section 3  Prescriptions
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : * One row per prescription item of a target (AnatomyRole = 2). The renderer
--             combines TOTAL DOSE and DOSE PER FRACTION per prescription and target.
--           * ItemValue units differ between sites (cGy or Gy); the renderer normalises
--             values using the unit in ItemValue or ItemValueUnit. A missing unit is reported,
--             not guessed, unless config: dose_unit_fallback is set.
--           * Retired and erroneous prescriptions are excluded.
--           * This is a simplified example. Isodose-based and multi-level prescriptions
--             may need additional local logic.
SELECT
    c.CourseId,
    rx.DimPrescriptionID,
    rx.PrescriptionName,
    rx.Site,
    rx.Revision,
    rx.Status,
    rx.NumberOfFractions,
    rx.Technique,
    rx.ApprovedOn,
    rx.ApprovedBy,
    a.AnatomyName,
    a.ItemType,
    a.ItemValue,
    a.ItemValueUnit
FROM DWH.FactPatientPrescription fpp
JOIN DWH.DimPrescription rx         ON rx.DimPrescriptionID = fpp.DimPrescriptionID
JOIN DWH.DimPrescriptionAnatomy a   ON a.DimPrescriptionAnatomyID = fpp.DimPrescriptionAnatomyID
LEFT JOIN DWH.DimCourse c           ON c.DimCourseID = fpp.DimCourseID
WHERE fpp.DimPatientID = ?
  AND rx.Status NOT IN ('ErrorOut', 'Retired')
  AND a.AnatomyRole = 2
  AND a.ItemType IN ('TOTAL DOSE', 'DOSE PER FRACTION')
ORDER BY c.CourseId, rx.PrescriptionName, rx.Revision DESC, a.AnatomyName;

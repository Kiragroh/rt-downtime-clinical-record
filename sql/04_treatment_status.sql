-- Sections 4 and 5  Treatment status and setup notes
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : * Plans with at least one treated fraction (courses in progress or completed).
--           * Dose values refer to the primary reference point of the plan.
--           * SetupNote is taken from the first treatment field (non-setup field) recorded for
--             the plan; MachineId from the most recent treatment record.
SELECT
    c.CourseId,
    pl.PlanSetupId,
    pl.PrimaryRefPointId,
    pl.NoFractionsPlanned,
    pl.NoFractionsTreated,
    pl.NoFractionsRemaining,
    pl.PrimaryRefPointPlanned,
    pl.PrimaryRefPointDelivered,
    pl.FirstDayOfTreatment,
    pl.LastDayOfTreatment,
    pl.RTTreatmentTechnique,
    fld.SetupNote,
    mach.MachineId
FROM DWH.DimPlan pl
JOIN DWH.DimCourse c ON c.DimCourseID = pl.DimCourseID
OUTER APPLY (
    SELECT TOP 1 df.SetupNote
    FROM DWH.FactTreatmentHistory fth
    JOIN DWH.DimField df ON df.DimFieldID = fth.DimFieldID
    WHERE fth.DimPlanID = pl.DimPlanID
      AND df.SetupFieldFlag = 0
    ORDER BY fth.TreatmentRecordDateTime ASC, fth.DimFieldID ASC
) fld
OUTER APPLY (
    SELECT TOP 1 dm.MachineId
    FROM DWH.FactTreatmentHistory fth
    JOIN DWH.DimMachine dm ON dm.DimMachineID = fth.DimActualMachineID
    WHERE fth.DimPlanID = pl.DimPlanID
    ORDER BY fth.TreatmentRecordDateTime DESC
) mach
WHERE c.DimPatientID = ?
  AND pl.NoFractionsTreated > 0
ORDER BY c.CourseId, pl.PlanSetupId;

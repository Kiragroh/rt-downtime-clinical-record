-- Section 2  Diagnoses
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : ENU description columns are used. Replace the ENU suffix with your site language
--           (e.g. DEU, FRA) if diagnoses are maintained in another language.
SELECT
    dc.DiagnosisCode,
    COALESCE(NULLIF(fpd.DiagnosisDescription, ''),
             dc.DiagnosisClinicalDescriptionENU,
             dc.DiagnosisFullTitleENU)      AS Diagnosis,
    dx.SiteDescENU                          AS Region,
    fpd.DxDate,
    RTRIM(fpd.TStage)                       AS TStage,
    RTRIM(fpd.NStage)                       AS NStage,
    RTRIM(fpd.MStage)                       AS MStage,
    fpd.HistologyCode,
    fpd.PathologyComments,
    fpd.Comments
FROM DWH.FactPatientDiagnosis fpd
JOIN DWH.DimDiagnosisCode dc ON dc.DimDiagnosisCodeID = fpd.DimDiagnosisCodeID
LEFT JOIN DWH.DimDxSite dx   ON dx.DimDxSiteID = fpd.DimDxSiteID
WHERE fpd.DimPatientID = ?
ORDER BY fpd.DxDate DESC;

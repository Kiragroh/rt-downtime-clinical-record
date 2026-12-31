-- Section 1  Patient status flags
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : Status icons are defined locally. Their descriptions are mapped to flag labels
--           (e.g. prior radiotherapy, implanted device) in config: status_flags.
--           A flag without any matching row is shown as "Not recorded", never as "No".
SELECT
    dsi.StatusIconDescription,
    si.ActiveEntryIndicator,
    si.TransLogDateTime
FROM DWH.FactPatientStatusIcon si
JOIN DWH.DimStatusIcon dsi ON dsi.DimStatusIconID = si.DimStatusIconID
WHERE si.DimPatientID = ?
ORDER BY dsi.StatusIconDescription, si.TransLogDateTime DESC;

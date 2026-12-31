-- Section 11  Clinical journal (current and superseded versions)
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : JournalValidEntryIndicator = 'Y' marks the current version; 'N' marks
--           superseded versions, which are listed separately.
SELECT
    j.JournalTypeDescription,
    j.JournalDate,
    j.ApprovedFlag,
    j.JournalRevisionNumber,
    j.JournalValidEntryIndicator,
    u.DisplayName        AS Author,
    CAST(j.JournalText AS NVARCHAR(MAX)) AS JournalText
FROM DWH.DimPatientJournal j
LEFT JOIN DWH.DimUser u ON u.DimUserID = j.DimUserID_Author
WHERE j.DimPatientID = ?
  AND j.JournalText IS NOT NULL
ORDER BY j.JournalDate DESC;

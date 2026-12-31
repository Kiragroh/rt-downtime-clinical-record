-- Section 10  Questionnaires
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : Questions without a recorded answer are kept and shown as "Not documented"
--           only if config: questionnaires.show_unanswered is true.
SELECT
    dq.QuestionnaireTitle,
    fq.QuestionnaireDateTime,
    du.DisplayName       AS UserName,
    dq.QuestionNumber,
    dq.QuestionText,
    fq.PatientResponse
FROM DWH.FactQuestionnaires fq
JOIN DWH.DimQuestionnaires dq ON dq.DimQuestionnairesID = fq.DimQuestionnairesID
LEFT JOIN DWH.DimUser du      ON du.ctrAppUserSer = TRY_CAST(fq.TransLogUserId AS BIGINT)
WHERE fq.DimPatientID = ?
  AND fq.ResponseValidEntryIndicator = 'Y'
  AND dq.QuestionText IS NOT NULL
ORDER BY fq.QuestionnaireDateTime DESC, dq.QuestionnaireTitle, dq.QuestionNumber;

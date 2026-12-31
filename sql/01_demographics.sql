-- Section 1  Patient demographics (plus patient note and social history used in section 7)
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : * PatientLanguage is the recorded preferred language. A need for an interpreter
--             is not a standard field; map it locally (see config: interpreter_flag).
--           * Admission status: latest DimPatientAdmissionStatus row (inpatient / outpatient).
--           * Treating physician = primary oncologist; referring physician = primary referrer.
SELECT
    dp.PatientId,
    dp.PatientLastName,
    dp.PatientFirstName,
    dp.PatientDateOfBirth,
    gnd.GenderENU                         AS Sex,
    dp.PatientLanguage,
    dp.PatientFullAddress,
    dp.PatientHomePhone,
    dp.PatientMobilePhone,
    dp.PatientEMailAddress,
    adm.InPatientFlag,
    onc.DoctorFullName                    AS TreatingPhysician,
    ref.DoctorFullName                    AS ReferringPhysician,
    ref.DoctorSpecialty                   AS ReferringSpecialty,
    ref.DoctorPrimaryPhoneNumber          AS ReferringPhone,
    dp.PatientEmergencyContactFullName    AS EmergencyContactName,
    dp.PatientEmergencyContactRelationship AS EmergencyContactRelationship,
    COALESCE(NULLIF(dp.PatientEmergencyContactMobilePhone, ''),
             dp.PatientEmergencyContactHomePhone) AS EmergencyContactPhone,
    dp.PatientNotes,
    dp.PatientComment,
    dp.SmokingUseStatus,
    dp.AlcoholUseStatus
FROM DWH.DimPatient dp
LEFT JOIN DWH.GetPatientsDemographicsInfo gnd ON gnd.DimPatientID = dp.DimPatientID
LEFT JOIN DWH.FactPatient fp                  ON fp.DimPatientID = dp.DimPatientID
LEFT JOIN DWH.DimDoctor onc                   ON onc.DimDoctorID = fp.DimPrimaryOncologistID
                                             AND onc.DimDoctorID <> 0
LEFT JOIN DWH.DimDoctor ref                   ON ref.DimDoctorID = fp.DimPrimaryReferringPhysicianID
                                             AND ref.DimDoctorID <> 0
OUTER APPLY (
    SELECT TOP 1 pas.InPatientFlag
    FROM DWH.DimPatientAdmissionStatus pas
    WHERE pas.DimPatientID = dp.DimPatientID
    ORDER BY pas.HstryDateTime DESC
) adm
WHERE dp.DimPatientID = ?
  AND dp.DimPatientID <> 0;

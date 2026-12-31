-- Section 7  Additional information: allergies (also used for the drug-allergy status flag)
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : DimDateID_AllergyStartedOn is an integer date key (yyyymmdd).
--           NoKnownAllergy is only reported when explicitly recorded. An empty result is
--           shown as "Not recorded", never as "No allergy".
SELECT
    fa.AllergyDescription,
    fa.AllergyTypeDesc,
    fa.AllergicReaction,
    fa.AllergySeverityDescripton,
    fa.NoKnownAllergy,
    fa.DimDateID_AllergyStartedOn
FROM DWH.FactPatientAllergy fa
WHERE fa.DimPatientID = ?
  AND fa.ValidEntryIndicator = 'Y'
ORDER BY fa.AllergyDescription;

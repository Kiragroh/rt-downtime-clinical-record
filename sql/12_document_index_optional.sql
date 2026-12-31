-- Optional  Document index (disabled by default; config: document_appendix.enabled)
-- Params  : ? = PatientId (string), not DimPatientID
-- Access  : read-only SELECT against the ARIA clinical database (schema dbo, not DWH),
--           which needs a separate read-only account.
-- Notes   : Lists document metadata only (type, template, dates). It does not read or copy
--           files and deliberately omits storage paths. Selected document types can be
--           appended by a local process; this example only lists them.
SELECT
    nt.note_typ_desc               AS DocumentType,
    vn.template_name               AS TemplateName,
    vn.note_tstamp                 AS DocumentDate,
    vn.appr_tstamp                 AS ApprovalDate
FROM dbo.Patient p
JOIN dbo.pt ON pt.patient_ser = p.PatientSer
JOIN dbo.visit_note vn ON vn.pt_id = pt.pt_id AND vn.valid_entry_ind = 'Y'
LEFT JOIN dbo.note_typ nt ON nt.note_typ = vn.note_typ
WHERE p.PatientId = ?
ORDER BY vn.note_tstamp DESC;

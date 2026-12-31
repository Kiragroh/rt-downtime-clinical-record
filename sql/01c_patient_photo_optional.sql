-- Section 1  Patient photo (optional; config: output.photo = "aria")
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : A photo helps to confirm patient identity during downtime when no other
--           system is available. It is only queried when explicitly enabled. Otherwise
--           the renderer draws a neutral placeholder.
SELECT TOP 1
    pp.Picture
FROM DWH.DimPatientPhoto pp
WHERE pp.DimPatientID = ?
  AND pp.Picture IS NOT NULL
ORDER BY pp.DimPatientPhotoID DESC;

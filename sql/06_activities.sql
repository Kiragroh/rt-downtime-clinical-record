-- Sections 6 and 8  Workflow milestones and upcoming appointments
-- Params  : ? = DimPatientID
-- Access  : read-only SELECT.
-- Notes   : * Returns all scheduled activities that were not deleted or cancelled.
--           * Workflow milestones are derived in Python from activity names and categories
--             using config: workflow_milestones, because activity catalogues are site-specific.
--           * Upcoming appointments are the open activities from today onwards
--             (config: upcoming_appointments).
--           * ENU name columns are used. Replace the ENU suffix with your site language if your
--             activity catalogue is maintained in another language.
SELECT
    d.DerivedAppointmentTaskDate,
    d.AppointmentDateTime,
    a.ActivityNameENU      AS ActivityName,
    a.ActivityCategoryENU  AS ActivityCategory,
    d.AppointmentStatus,
    COALESCE(dd.DoctorFullName, ds.StaffFullName, du.DisplayName) AS Staff,
    m.MachineId            AS Location
FROM DWH.DimActivityTransaction d
JOIN DWH.DimActivity a ON a.ctrActivitySer = d.ctrActivitySer
LEFT JOIN DWH.DimDoctor dd ON dd.ctrResourceSer = d.ctrResourceSer AND dd.DimDoctorID <> 0
LEFT JOIN DWH.DimStaff  ds ON ds.ctrResourceSer = d.ctrResourceSer AND ds.DimStaffID <> 0
LEFT JOIN DWH.InSightiveResourceMachine m ON m.ctrResourceSer = d.ctrResourceSer
LEFT JOIN DWH.DimUser du   ON du.DimUserID = d.DimUserID_ActivityCompletedBy
WHERE d.DimPatientID = ?
  AND d.AppointmentStatus NOT IN ('Deleted', 'Cancelled')
ORDER BY d.DerivedAppointmentTaskDate, d.AppointmentDateTime;

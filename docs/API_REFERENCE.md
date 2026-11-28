# FlowHCM API Reference & Endpoints Catalog

This document catalogs all discovered endpoints across FlowHCM REST services, their HTTP methods, and frontend service functions.

**Base URL**: `https://<your-api-host>/api`  
**Portal URL**: `https://<your-company>.flowhcm.com`

## Table of Contents
- [Attendance Requests](#attendance-requests) (12 endpoints)
- [Attendance Analysis & Clock Punch](#attendance-analysis-and-clock-punch) (6 endpoints)
- [Attendance Exemptions](#attendance-exemptions) (9 endpoints)
- [Shift Requests](#shift-requests) (14 endpoints)
- [Remote Work Requests](#remote-work-requests) (10 endpoints)
- [Attendance Amendments & Close](#attendance-amendments-and-close) (16 endpoints)
- [Attendance Close](#attendance-close) (10 endpoints)
- [Attendance Reports](#attendance-reports) (81 endpoints)
- [Leave Requests](#leave-requests) (17 endpoints)
- [Leave Reports](#leave-reports) (20 endpoints)
- [Leave Approvals](#leave-approvals) (10 endpoints)
- [Expense & Reimbursement Claims](#expense-and-reimbursement-claims) (14 endpoints)
- [Expense Reports](#expense-reports) (16 endpoints)
- [HelpDesk & Support Tickets](#helpdesk-and-support-tickets) (15 endpoints)
- [HelpDesk Reports](#helpdesk-reports) (8 endpoints)
- [Training Requests](#training-requests) (13 endpoints)
- [Training Reports](#training-reports) (6 endpoints)
- [Training Approvals](#training-approvals) (8 endpoints)
- [Overtime Requests](#overtime-requests) (14 endpoints)
- [Advance Salary Requests](#advance-salary-requests) (12 endpoints)
- [Loan Requests](#loan-requests) (9 endpoints)
- [Loan Adjustments](#loan-adjustments) (9 endpoints)
- [Payroll Approvals](#payroll-approvals) (11 endpoints)
- [Payroll Reports & Payslips](#payroll-reports-and-payslips) (100 endpoints)
- [Payroll Setup](#payroll-setup) (41 endpoints)
- [Performance Evaluation](#performance-evaluation) (22 endpoints)
- [Performance Approvals](#performance-approvals) (8 endpoints)
- [Performance Reports](#performance-reports) (20 endpoints)
- [Performance Setup](#performance-setup) (38 endpoints)
- [Recruitment Approvals](#recruitment-approvals) (6 endpoints)
- [Recruitment Reports](#recruitment-reports) (16 endpoints)
- [Employee Management](#employee-management) (67 endpoints)
- [Employee Approvals](#employee-approvals) (14 endpoints)
- [Organization Holidays](#organization-holidays) (4 endpoints)
- [Organization Gazetted Holidays](#organization-gazetted-holidays) (6 endpoints)
- [Organization Departments](#organization-departments) (7 endpoints)
- [Organization Closing](#organization-closing) (5 endpoints)
- [Organization Month Close](#organization-month-close) (4 endpoints)
- [System Logs](#system-logs) (5 endpoints)
- [Dashboard & ESS](#dashboard-and-ess) (79 endpoints)
- [Notifications & Alerts](#notifications-and-alerts) (6 endpoints)
- [Auth & Account](#auth-and-account) (10 endpoints)
- [Common & Shared](#common-and-shared) (18 endpoints)

**Total Endpoints Discovered**: 816

## Attendance Requests
Endpoints count: **12**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/attendanceReport/DownloadAttendanceReport` | `downloadAttendanceReport` | Download report or template file |
| `POST` | `/attendanceRequest/AttendanceApprovalRouteData` | `getAttendanceApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/attendanceRequest/CancelAttendanceRequest` | `cancelAttendanceRequest` | Cancel or delete existing record |
| `GET` | `/attendanceRequest/DownloadAttendanceRequestTemplate` | `downloadAttendanceRequestTemplate` | Download report or template file |
| `POST` | `/attendanceRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/attendanceRequest/FillGridMultiReq` | `fillGridForMultiReq` | Grid pagination and search filter |
| `GET` | `/attendanceRequest/GetAttendanceData` | `GetAttendanceData` | Core service endpoint |
| `GET` | `/attendanceRequest/GetAttendanceRequestCompareData` | `GetAttendanceRequestCompareData` | Core service endpoint |
| `POST` | `/attendanceRequest/InsertAttendanceRequest` | `insertRequest` | Create / Submit new record |
| `POST` | `/attendanceRequest/SaveEmployeeAttendanceRequestFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/attendanceRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/attendanceRequest/SendExcelEmail` | `sendExcelEmail` | Trigger automated notification email |

## Attendance Analysis & Clock Punch
Endpoints count: **6**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `GET` | `/attendanceAnalysis/GetAttendanceData` | `getAttendanceData` | Core service endpoint |
| `POST` | `/attendanceAnalysis/InsertAttendance` | `addAttendance` | Create / Submit new record |
| `POST` | `/attendanceAnalysis/InsertRemoteWork` | `addRemoteWork` | Create / Submit new record |
| `GET` | `/attendanceAnalysis/ValidateManualattendance` | `validateAttendanceAnalysis` | Core service endpoint |
| `POST` | `/attendanceRequest/InsertAttendanceRequest` | `insertRequest` | Create / Submit new record |
| `POST` | `/attendanceRequest/SendEmail` | `sendEmail` | Trigger automated notification email |

## Attendance Exemptions
Endpoints count: **9**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/ExemptionRequest/CancelExemeptRequest` | `cancelExemptionRequest` | Cancel or delete existing record |
| `POST` | `/ExemptionRequest/ExemptionRequestRouteData` | `getExemptionRequestRouteData` | Approval hierarchy and workflow route |
| `POST` | `/ExemptionRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/ExemptionRequest/GetExemptionData` | `GetExemptionData` | Core service endpoint |
| `GET` | `/ExemptionRequest/GetExemptionRequestDetail` | `getExemptionRequestDetail` | Core service endpoint |
| `GET` | `/ExemptionRequest/GetExemptionRequestDropDownData` | `GetExemptionRequestDropDownData` | Fetch lookup dropdown options |
| `POST` | `/ExemptionRequest/InsertExemption` | `addExemption` | Create / Submit new record |
| `POST` | `/ExemptionRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/attendanceRequest/CancelAttendanceRequestMultiple` | `cancelAttendanceRequestMultiple` | Cancel or delete existing record |

## Shift Requests
Endpoints count: **14**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `GET` | `/Common/GetEmployeeAttendanceDropDownData` | `getEmployeeAttendanceDetailDropDownData` | Fetch lookup dropdown options |
| `POST` | `/ShiftRequest/CancelShiftRequest` | `cancelShiftRequest` | Cancel or delete existing record |
| `GET` | `/ShiftRequest/DownloadIrregularShiftTemplate` | `downloadIrregularShiftTemplate` | Download report or template file |
| `POST` | `/ShiftRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/ShiftRequest/GetEmployeeCurrentShift` | `getEmpCurrentShiftData` | Core service endpoint |
| `POST` | `/ShiftRequest/GetEmployeeCurrentShiftMulti` | `getEmpCurrentShiftDataMulti` | Core service endpoint |
| `GET` | `/ShiftRequest/GetEmployeeShifts` | `getEmployeeShifts` | Core service endpoint |
| `POST` | `/ShiftRequest/InsertEmployeeShiftRequest` | `insertEmployeeShiftRequest` | Create / Submit new record |
| `POST` | `/ShiftRequest/InsertMultipleEmployeeShiftRequest` | `insertMultipleEmployeeShiftRequest` | Create / Submit new record |
| `POST` | `/ShiftRequest/InsertMultipleEmployeeShiftRequests` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/ShiftRequest/SaveIrregularShiftFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/ShiftRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `GET` | `/ShiftRequest/ShiftApprovalRouteData` | `getShiftApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/attendanceRequest/SendExcelEmail` | `sendMultiEmail` | Trigger automated notification email |

## Remote Work Requests
Endpoints count: **10**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/RemoteWorkRequest/CancelRemoteWorkRequest` | `cancelRemoteWorkRequest` | Cancel or delete existing record |
| `GET` | `/RemoteWorkRequest/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `POST` | `/RemoteWorkRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/RemoteWorkRequest/GetRemoteWorkDetailData` | `GetRemoteWorkRequestDetailData` | Core service endpoint |
| `POST` | `/RemoteWorkRequest/InsertRemoteWorkRequest` | `insertRequest` | Create / Submit new record |
| `POST` | `/RemoteWorkRequest/RemoteWorkApprovalRouteData` | `getRemoteWorkApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/RemoteWorkRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `GET` | `/attendanceReport/DownloadAttendanceReport` | `downloadAttendanceReport` | Download report or template file |
| `POST` | `/attendanceRequest/SaveEmployeeAttendanceRequestFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/attendanceRequest/SendExcelEmail` | `sendExcelEmail` | Trigger automated notification email |

## Attendance Amendments & Close
Endpoints count: **16**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/AmmendAttendance/AddAttendanceRepost` | `addAttendanceRepost` | Create / Submit new record |
| `POST` | `/AmmendAttendance/AddPenalty` | `addPenalty` | Create / Submit new record |
| `POST` | `/AmmendAttendance/DeleteRemoteWork` | `deleteRemoteWork` | Cancel or delete existing record |
| `GET` | `/AmmendAttendance/DownloadAttendanceRegisterTemplate` | `downloadAttendanceRegisterTemplate` | Download report or template file |
| `POST` | `/AmmendAttendance/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/AmmendAttendance/GetAttendanceRepostHistory` | `fillGridRepostHistory` | Core service endpoint |
| `GET` | `/AmmendAttendance/GetBreakTimeForAmmendAttendance` | `getBreakTimeForAmmendAttendance` | Core service endpoint |
| `GET` | `/AmmendAttendance/GetLogsForAmmendAttendance` | `getLogsForAmmendAttendance` | Core service endpoint |
| `GET` | `/AmmendAttendance/GetPenaltyRepostHistory` | `fillGridViewPenaltyHistory` | Core service endpoint |
| `GET` | `/AmmendAttendance/GetRemoteWorkForAmmendAttendance` | `getRemoteWorkForAmmendAttendance` | Core service endpoint |
| `POST` | `/AmmendAttendance/InsertBreakDetail` | `addBreakData` | Create / Submit new record |
| `POST` | `/AmmendAttendance/ResetAttendance` | `resetAttendance` | Core service endpoint |
| `POST` | `/AmmendAttendance/SaveAmmendAttendanceRegisterFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/AmmendAttendance/Update` | `updateAttendance` | Core service endpoint |
| `POST` | `/AmmendAttendance/updateManualLogData` | `updateLogData` | Core service endpoint |
| `POST` | `/AmmendAttendance/updateRemoteWorkData` | `updateRemoteWorkData` | Core service endpoint |

## Attendance Close
Endpoints count: **10**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/AttendanceClose/AttendanceCloseApprovalRouteData` | `getAttendanceCloseApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/AttendanceClose/DeleteAttendanceCloseRequest` | `cancelAttendanceCloseRequest` | Cancel or delete existing record |
| `POST` | `/AttendanceClose/DownloadAttendanceCloseExcel` | `downloadAttendanceCloseExcel` | Download report or template file |
| `POST` | `/AttendanceClose/DownloadAttendanceClosePdf` | `downloadAttendanceClosePdf` | Download report or template file |
| `POST` | `/AttendanceClose/DownloadExcelAttendanceClose` | `downloadExcel` | Download report or template file |
| `POST` | `/AttendanceClose/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/AttendanceClose/GetAttendanceCloseData` | `getEmpAttendanceCloseDataMulti` | Core service endpoint |
| `GET` | `/AttendanceClose/GetMonthDropDownData` | `getAttendanceCloseDropDownData` | Fetch lookup dropdown options |
| `POST` | `/AttendanceClose/InsertAttendanceCloseRequest` | `insertAttendanceCloseRequest` | Create / Submit new record |
| `POST` | `/attendanceRequest/SendExcelEmail` | `sendMultiEmail` | Trigger automated notification email |

## Attendance Reports
Endpoints count: **81**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/AttendanceReport/DownloadEmployeeAttendanceRequestReport` | `downloadAttendanceRequestEmployeesReport` | Download report or template file |
| `POST` | `/AttendanceReport/DownloadEmployeeExemptionRequestReport` | `downloadExemptionRequestEmployeesReport` | Download report or template file |
| `POST` | `/AttendanceReport/DownloadExcelEmployeeAttendanceRequest` | `downloadExcelEmployeeAttendanceRequestReportForEmployees` | Download report or template file |
| `POST` | `/AttendanceReport/DownloadExcelEmployeeExemptionRequest` | `downloadExcelEmployeeExemptionRequestReportForEmployees` | Download report or template file |
| `POST` | `/AttendanceReport/DownloadPDFBreakLogReport` | `downloadPDFBreakLogReport` | Download report or template file |
| `POST` | `/AttendanceReport/FillReport` | `getAttendanceRequestEmployeesReport` | Core service endpoint |
| `POST` | `/attendanceReport/DownloadAbsentReport` | `downloadAbsentReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadAttendanceCloseReport` | `downloadAttendanceCloseReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadAttendanceReport` | `downloadAttendanceReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadAttendanceSummaryReport` | `downloadAttendanceSummaryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadBreakReport` | `downloadBreakReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadEXCELattendanceTurnoverReport` | `downloadExcelattendanceTurnoverReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadEarlyComersReport` | `downloadEarlyComersReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadEarlyLeaverReport` | `downloadEarlyLeaverReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadEmployeeAttendanceDetailReplicaReport` | `downloadEmployeeAttendanceDetailReplicaReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAbsentReport` | `downloadExcelAbsentReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAttendanceActivityReport` | `downloadExcelAttendanceActivityReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAttendanceDetailReport` | `downloadExcelAttendanceDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAttendanceRegisterDetailReport` | `downloadExcelEmployeeAttendanceRegisterDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAttendanceRegisterReport` | `downloadExcelEmployeeAttendanceRegisterReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelAttendanceSummaryReport` | `downloadExcelAttendanceSummaryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelBreakDetailReport` | `downloadEXCELBreakDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelBreakLogReport` | `downloadEXCELBreakLogReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelConsecutiveDaysReport` | `downloadExcelConsecutiveDaysReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelEarlyComersReport` | `downloadExcelEarlyComersReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelEarlyLeaversReport` | `downloadExcelEarlyLeaversReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelEmployeeAttendanceDetailReplicaReport` | `downloadExcelEmployeeAttendanceDetailReplicaReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelForUploadAttendanceRegisterReport` | `downloadExcelForUploadEmployeeAttendanceRegisterReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelIrregularShiftReport` | `downloadExcelIrregularShiftReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelLateComersReport` | `downloadExcelLateComersReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelLocationDetailReport` | `downloadExcellocationDetail` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelLocationWiseActivityReport` | `downloadExcelLocationWiseActivityReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelManualEntryReport` | `downloadExcelManualEntryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelManualLogReport` | `downloadExcelManualLogReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelMissingAttendanceReport` | `downloadExcelMissingAttendanceReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelSandwichReport` | `downloadEXCELSandwichReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelShiftHistoryReport` | `downloadExcelShiftHistoryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelShiftReport` | `downloadExcelShiftReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelStationWiseAttendanceReport` | `downloadExcelStationWiseAttendanceReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelWorkScheduleReport` | `downloadExcelWorkScheduleReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelWorkSheetDetailReport` | `downloadExcelWorkSheetDetail` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelWorkSheetSummaryReport` | `downloadExcelWorkSheetSummary` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelattendanceActivityLogsReport` | `downloadExcelattendanceActivityLogsReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadExcelattendancereportnew` | `DownloadExcelattendancereportnew` | Download report or template file |
| `POST` | `/attendanceReport/DownloadIrregularShiftReport` | `downloadIrregularShiftReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadLateComersReport` | `downloadLateComersReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadManualEntryReport` | `downloadPDFManualEntryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadManualLogReport` | `downloadPDFManualLogReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadMissingAttendanceReport` | `downloadPDFMissingAttendanceReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadPDFConsecutiveDaysReport` | `downloadPDFConsecutiveDaysReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadPDFLocationDetailReport` | `downloadPDFLocationDetail` | Download report or template file |
| `POST` | `/attendanceReport/DownloadPDFLocationWiseActivityReport` | `downloadPDFLocationWiseActivityReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadPDFattendanceActivityLogsReport` | `downloadPDFattendanceActivityLogsReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadPDFattendanceTurnoverReport` | `downloadPDFattendanceTurnoverReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadReport` | `downloadAttendanceDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadReportAttendanceRegisterDetailReport` | `downloadAttendanceRegisterDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadReportAttendanceRegisterReport` | `downloadAttendanceRegisterReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadSandwichReport` | `downloadSandwichReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadShiftHistoryReport` | `downloadShiftHistoryReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadShiftReport` | `downloadShiftReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadStationWiseAttendanceReport` | `downloadStationWiseAttendanceReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadWorkScheduleReport` | `downloadWorkScheduleReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadWorkSheetDetailReport` | `downloadWorkSheetDetailReport` | Download report or template file |
| `POST` | `/attendanceReport/DownloadWorkSheetSummaryReport` | `downloadWorkSheetSummaryReport` | Download report or template file |
| `POST` | `/attendanceReport/Downloadattendancereportnew` | `Downloadattendancereportnew` | Download report or template file |
| `POST` | `/attendanceReport/FillAbsentReport` | `fillEmployeeAbsentReport` | Absent deduction days report |
| `POST` | `/attendanceReport/FillAttendanceActivityLogs` | `getAttendanceActivityLogsReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillBreakLogReport` | `fillBreakLogReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillBreakReport` | `fillEmployeeBreakReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillEarlyLeaverReport` | `fillEmployeeEarlyLeaverReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillEarlyReport` | `fillEmployeeEarlyReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillLateReport` | `fillEmployeeLateReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillLocationReport` | `fillLocationDetailReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillManualEntryReport` | `fillManualEntryReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillManualLogsReport` | `fillManualLogsReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillMissingAttendanceReport` | `fillEmployeeMissingAttendanceReport` | Core service endpoint |
| `POST` | `/attendanceReport/FillReport` | `getSandwichReport` | Core service endpoint |
| `GET` | `/attendanceReport/GetEmployeeAttendanceDropDownData` | `getEmployeeAttendanceDetailDropDownData` | Fetch lookup dropdown options |
| `POST` | `/attendanceReport/GetEmployeeAttendanceImage` | `getAttendanceImage` | Core service endpoint |
| `POST` | `/attendanceReport/downloadAttendanceClubSandwich` | `downloadAttendanceClubSandwich` | Core service endpoint |
| `POST` | `/payrollReport/DownloadPDFShiftWiseReport` | `downloadShiftWiseReport` | Download report or template file |

## Leave Requests
Endpoints count: **17**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/LeaveReport/DownloadLeaveRequestReport` | `downloadLeaveRequestReport` | Download report or template file |
| `POST` | `/LeaveRequest/CancelLeaveRequestMultiple` | `cancelLeaveRequestMultiple` | Cancel or delete existing record |
| `GET` | `/LeaveRequest/DownloadLeaveRequestTemplate` | `downloadLeaveRequestTemplate` | Download report or template file |
| `POST` | `/LeaveRequest/SaveLeaveRequestDataFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/leaveRequest/CancelLeaveRequest` | `cancelLeaveRequest` | Cancel or delete existing record |
| `POST` | `/leaveRequest/DeleteLeaveType` | `deleteLeaveTypeData` | Cancel or delete existing record |
| `GET` | `/leaveRequest/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `POST` | `/leaveRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/leaveRequest/GetLeaveDayCount` | `getLeaveDayCount` | Core service endpoint |
| `GET` | `/leaveRequest/GetLeaveRequestDropDownData` | `getLeaveRequestDropDownData` | Fetch lookup dropdown options |
| `POST` | `/leaveRequest/GetLeaveTypeDurationData` | `getLeaveTypeDurationData` | Core service endpoint |
| `POST` | `/leaveRequest/InsertLeaveRequest` | `addLeaveRequest` | Create / Submit new record |
| `POST` | `/leaveRequest/LeaveApprovalRouteData` | `getLeaveApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/leaveRequest/LeaveBalanceData` | `getLeaveBalanceData` | Fetch employee quota & balance calculations |
| `POST` | `/leaveRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/leaveRequest/SendEmailForExcel` | `SendEmailsExcel` | Trigger automated notification email |
| `POST` | `/leaveRequest/ShowStationDropDown` | `ShowStationDropDown` | Fetch lookup dropdown options |

## Leave Reports
Endpoints count: **20**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/LeaveReport/DownloadEmployeeLeaveRequestReport` | `downloadLeaveRequestEmployeesReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadExcelEmployeeLeaveBalance` | `downloadExcelEmployeeLeaveBalance` | Download report or template file |
| `POST` | `/LeaveReport/DownloadExcelEmployeeLeaveLedger` | `downloadExcelEmployeeLeaveLedger` | Download report or template file |
| `POST` | `/LeaveReport/DownloadExcelEmployeeLeaveQuota` | `downloadEXCELEmployeeLeaveQuota` | Download report or template file |
| `POST` | `/LeaveReport/DownloadExcelEmployeeLeaveRequest` | `downloadExcelEmployeeLeaveRequestReportForEmployees` | Download report or template file |
| `POST` | `/LeaveReport/DownloadExcelEmployeeLeaveSummary` | `downloadExcelEmployeeLeaveSummary` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveBalanceReport` | `downloadLeaveBalanceReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveLedgerReport` | `downloadLeaveLedgerReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveQuotaReport` | `downloadLeaveQuotaReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveRequestReport` | `downloadLeaveRequestReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveSummaryReport` | `downloadLeaveSummaryReport` | Download report or template file |
| `POST` | `/LeaveReport/DownloadLeaveTrendReport` | `downloadLeaveTrendReport` | Download report or template file |
| `POST` | `/LeaveReport/FillLeaveBalanceReport` | `fillLeaveBalanceReport` | Fetch employee quota & balance calculations |
| `POST` | `/LeaveReport/FillLeaveLedgerReport` | `fillLeaveLedgerReport` | Core service endpoint |
| `POST` | `/LeaveReport/FillLeaveQuotaReport` | `fillLeaveQuotaReport` | Core service endpoint |
| `POST` | `/LeaveReport/GetIndiviualEmployeeData` | `getindiviualEmployeeData` | Core service endpoint |
| `GET` | `/LeaveReport/GetLeaveReporDropDownData` | `getLeaveReportsDropDownData` | Fetch lookup dropdown options |
| `POST` | `/LeaveReport/GetLeaveTrendData` | `getLeaveTrendData` | Core service endpoint |
| `POST` | `/LeaveReport/fillLeaveEmployeesSummaryReport` | `getLeaveRequestEmployeesReport` | Core service endpoint |
| `POST` | `/LeaveReport/fillLeaveSummaryReport` | `fillLeaveSummaryReport` | Core service endpoint |

## Leave Approvals
Endpoints count: **10**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/LeaveReport/DownloadLeaveRequestReport` | `downloadLeaveApprovalReport` | Download report or template file |
| `POST` | `/leaveApproval/ApprovedRejectLeave` | `forcefullyApprovedRequest` | Core service endpoint |
| `GET` | `/leaveApproval/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `POST` | `/leaveApproval/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/leaveApproval/GetLeaveApprovalRequestDropDownData` | `getLeaveApprovalRequestDropDownData` | Fetch lookup dropdown options |
| `POST` | `/leaveApproval/InsertLeaveRequest` | `addLeaveRequest` | Create / Submit new record |
| `POST` | `/leaveApproval/LeaveApprovalRouteData` | `getLeaveApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/leaveApproval/LeaveBalanceData` | `getLeaveBalanceData` | Fetch employee quota & balance calculations |
| `POST` | `/leaveApproval/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/leaveApproval/approvedRejectLeave` | `approveRejectLeave` | Core service endpoint |

## Expense & Reimbursement Claims
Endpoints count: **14**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/Expense/CancelExpenseRequestMultiple` | `cancelExpenseRequestMultiple` | Cancel or delete existing record |
| `GET` | `/Expense/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `GET` | `/Expense/DownloadExpenseDetailFile` | `downloadExpenseDetailFile` | Download report or template file |
| `POST` | `/Expense/ExpenseApprovalRouteData` | `getExpenseRouteData` | Approval hierarchy and workflow route |
| `POST` | `/Expense/ExpenseDetailData` | `getExpenseDetailData` | Core service endpoint |
| `POST` | `/Expense/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/Expense/GetExpenseDropDownData` | `getExpenseDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Expense/GetExpenseTypeCategoryWise` | `getExpenseTypeCategoryWise` | Core service endpoint |
| `POST` | `/Expense/InertExpenseRequestFromExcelSheet` | `saveExcelSheetData` | Core service endpoint |
| `POST` | `/Expense/InsertExpense` | `addExpense` | Create / Submit new record |
| `POST` | `/Expense/MarkFlagExpenseRequest` | `markFlagExpenseRequest` | Core service endpoint |
| `POST` | `/Expense/MarkPaid` | `markPaid` | Core service endpoint |
| `POST` | `/Expense/SendEmail` | `sendEmail` | Trigger automated notification email |
| `GET` | `/Expense/downloadExpenseTemplate` | `downloadExpenseTemplate` | Core service endpoint |

## Expense Reports
Endpoints count: **16**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/ExpenseReport/DownloadExcelEmployeeExpenseDetail` | `downloadEXCELEmployeeExpenseDetail` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExcelEmployeeExpenseQuota` | `downloadEXCELEmployeeExpenseQuota` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExcelExpenseAdviceReport` | `downloadEXCELEmployeeExpenseAdvice` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExcelExpenseDetailRequestReport` | `DownloadExcelExpenseDetailRequestReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExcelExpenseLedger` | `downloadEXCELExpenseLedger` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExcelExpenseSummaryReport` | `downloadEXCELEmployeeExpenseSummary` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpenseAdviceReport` | `downloadExpenseAdviceReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpenseDetailReport` | `downloadExpenseDetailReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpenseLedgerReport` | `downloadExpenseLedgerReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpensePDFRequestDetailReport` | `downloadExpenseDetailRequestReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpenseQuotaReport` | `downloadEmployeeQuotaReport` | Download report or template file |
| `POST` | `/ExpenseReport/DownloadExpenseSummaryReport` | `downloadExpenseSummaryReport` | Download report or template file |
| `POST` | `/ExpenseReport/FillReport` | `fillExpenseLedgerReport` | Core service endpoint |
| `GET` | `/ExpenseReport/GetExpenseReporDropDownData` | `getExpenseReportsDropDownData` | Fetch lookup dropdown options |
| `POST` | `/ExpenseReport/ShowExpenseDetailReport` | `getExpenseDetailReport` | Core service endpoint |
| `POST` | `/expenseReport/FillReport` | `fillExpenseSummaryReport` | Core service endpoint |

## HelpDesk & Support Tickets
Endpoints count: **15**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/TicketRequest/CancelTicket` | `CancelTicket` | Cancel or delete existing record |
| `GET` | `/TicketRequest/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `GET` | `/TicketRequest/DownloadTicketAttachmentFile` | `downloadTicketAttachmentFile` | Download report or template file |
| `POST` | `/TicketRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/TicketRequest/GetChats` | `GetChats` | Ticket message thread chat |
| `GET` | `/TicketRequest/GetTicketRequestDropDownData` | `GetTicketRequestDropDownData` | Fetch lookup dropdown options |
| `GET` | `/TicketRequest/GetTicketTDropDownData` | `GetTicketTDropDownData` | Fetch lookup dropdown options |
| `POST` | `/TicketRequest/InsertTicket` | `InsertTicket` | Create / Submit new record |
| `POST` | `/TicketRequest/InvolvedEmployee` | `InvolvedEmployee` | Core service endpoint |
| `POST` | `/TicketRequest/SaveChat` | `SaveChat` | Create / Submit new record |
| `POST` | `/TicketRequest/SendCancelTicketEmail` | `sendCancelTicketEmail` | Cancel or delete existing record |
| `POST` | `/TicketRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/TicketRequest/SendHelpdeskTicketsEmail` | `sendHelpdeskTicketsEmail` | Trigger automated notification email |
| `POST` | `/TicketRequest/SendInvolvedEmail` | `sendInvolveEmail` | Trigger automated notification email |
| `POST` | `/TicketRequest/UpdateStatus` | `UpdateStatus` | Core service endpoint |

## HelpDesk Reports
Endpoints count: **8**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/HelpdeskReport/FillReport` | `getTicketStatusReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadExcelTicketDetailReport` | `downloadExcelTicketDetailReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadExcelTicketStatusReport` | `downloadExcelTicketStatusReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadExcelTicketSummaryReport` | `downloadExcelTicketSummaryReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadPDFTicketDetailReport` | `downloadPDFTicketDetailReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadPDFTicketStatusReport` | `downloadPDFTicketStatusReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/downloadPDFTicketSummaryReport` | `downloadPDFTicketSummaryReport` | Core service endpoint |
| `POST` | `/HelpdeskReport/getTicketDropDownData` | `getTicketDropDownData` | Fetch lookup dropdown options |

## Training Requests
Endpoints count: **13**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/TrainingRequest/CancelTrainingRequest` | `cancelTrainingRequest` | Cancel or delete existing record |
| `GET` | `/TrainingRequest/DownloadTrainingDocument` | `downloadTrainingDocument` | Download report or template file |
| `POST` | `/TrainingRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/TrainingRequest/GetEmployeeScheduleData` | `getEmployeeScheduleData` | Core service endpoint |
| `GET` | `/TrainingRequest/GetTrainingCategoryDropDownData` | `GetTrainingCategoryDropDownData` | Fetch lookup dropdown options |
| `GET` | `/TrainingRequest/GetTrainingStatusDropDownData` | `GetTrainingStatusDropDownData` | Fetch lookup dropdown options |
| `GET` | `/TrainingRequest/GetTrainingTemplateDropDownData` | `GetTrainingTemplateDropDownData` | Fetch lookup dropdown options |
| `POST` | `/TrainingRequest/InsertTrainingRequest` | `addTrainingRequest` | Create / Submit new record |
| `POST` | `/TrainingRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/TrainingRequest/TrainingRequestDataForSchedule` | `trainingRequestDataForSchedule` | Core service endpoint |
| `POST` | `/TrainingRequest/TrainingRequestRouteData` | `getTrainingRequestApprovalRoutingData` | Approval hierarchy and workflow route |
| `POST` | `/TrainingRequest/TrainingTemplateURLs` | `getTrainingTemplateURLs` | Core service endpoint |
| `POST` | `/TrainingRequest/UpdateTraineesFromSchedulePopup` | `updateTraineesFromSchedulePopup` | Core service endpoint |

## Training Reports
Endpoints count: **6**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/TrainingReport/DownloadExcelTrainingFeedbackSummaryReport` | `downloadExcelTrainingFeedbackSummaryReport` | Download report or template file |
| `POST` | `/TrainingReport/DownloadExcelTrainingSummaryReport` | `downloadExcelTrainingSummaryReport` | Download report or template file |
| `POST` | `/TrainingReport/DownloadPDFTrainingFeedbackSummaryReport` | `downloadPDFTrainingFeedbackSummaryReport` | Download report or template file |
| `POST` | `/TrainingReport/DownloadPDFTrainingSummaryReport` | `downloadPDFTrainingSummaryReport` | Download report or template file |
| `POST` | `/TrainingReport/FillReport` | `getTrainingSummaryReport` | Core service endpoint |
| `GET` | `/TrainingReport/GetTrainingReportDropDownData` | `getTrainingReportsDropDownData` | Fetch lookup dropdown options |

## Training Approvals
Endpoints count: **8**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/TrainingApproval/ApprovedRejectTraining` | `approveRejectTraining` | Core service endpoint |
| `POST` | `/TrainingApproval/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/TrainingApproval/GetEmployeeScheduleData` | `getEmployeeScheduleData` | Core service endpoint |
| `POST` | `/TrainingApproval/InsertTrainingRequest` | `addTrainingRequest` | Create / Submit new record |
| `POST` | `/TrainingApproval/SendEmailForTrainingRequest` | `sendEmailForTrainingApproval` | Trigger automated notification email |
| `POST` | `/TrainingApproval/TrainingApprovalRouteData` | `getTrainingApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/TrainingApproval/TrainingRequestDataForSchedule` | `trainingRequestDataForSchedule` | Core service endpoint |
| `POST` | `/TrainingApproval/UpdateTraineesFromSchedulePopup` | `updateTraineesFromSchedulePopup` | Core service endpoint |

## Overtime Requests
Endpoints count: **14**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/IndiviualDeduction/SendExcelEmail` | `sendExcelEmail` | Trigger automated notification email |
| `GET` | `/OvertimeRequest/GetMultiOvertimeReasontypeDropDownData ` | `getovertimeRequestReasonTypeDropDownData` | Fetch lookup dropdown options |
| `POST` | `/PayrollApprovals/CancelPayrollRequestMultiple` | `cancelPayrollRequestMultiple` | Cancel or delete existing record |
| `POST` | `/PayrollApprovals/PayrollApprovalRouteData` | `getOvertrimeRouteData` | Approval hierarchy and workflow route |
| `GET` | `/overtimeRequest/DownloadOvertimeRequestTemplate` | `downloadOvertimeRequestTemplate` | Download report or template file |
| `POST` | `/overtimeRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/overtimeRequest/FillGridMultiOverTime` | `fillGridMultiOvertime` | Grid pagination and search filter |
| `POST` | `/overtimeRequest/GetEmployeeOTHoursData` | `getEmployeeOTHoursData` | Core service endpoint |
| `GET` | `/overtimeRequest/GetEmployeePaySlipPeriod` | `getEmployeePaySlipPeriod` | Core service endpoint |
| `GET` | `/overtimeRequest/GetOvertimeHours` | `getOvertimeHours` | Core service endpoint |
| `POST` | `/overtimeRequest/InsertMultiovertimeRequest` | `saveMultiOvertimeData` | Create / Submit new record |
| `POST` | `/overtimeRequest/InsertovertimeRequest` | `addovertimeRequest` | Create / Submit new record |
| `POST` | `/overtimeRequest/SaveEmployeeOvertimeRequestFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/overtimeRequest/SendEmail` | `sendEmail` | Trigger automated notification email |

## Advance Salary Requests
Endpoints count: **12**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `GET` | `/AdvanceSalary/DownloadAdvanceSalaryTemplate` | `downloadAdvanceSalaryTemplate` | Download report or template file |
| `POST` | `/AdvanceSalary/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/AdvanceSalary/GetAdvanceSalaryDropDownData` | `getAdvanceSalaryDropDownData` | Fetch lookup dropdown options |
| `POST` | `/AdvanceSalary/GetAdvanceSalaryHistoryData` | `getAdvanceSalaryHistoryData` | Core service endpoint |
| `POST` | `/AdvanceSalary/InsertAdvanceSalary` | `addAdvanceSalary` | Create / Submit new record |
| `POST` | `/AdvanceSalary/MarkFlagAdvanceSalaryRequest` | `markFlagAdvanceSalaryRequest` | Core service endpoint |
| `POST` | `/AdvanceSalary/SaveEmployeeAdvanceSalaryFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/AdvanceSalary/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/IndiviualDeduction/SendExcelEmail` | `sendExcelEmail` | Trigger automated notification email |
| `POST` | `/PayrollApprovals/CancelPayrollRequestMultiple` | `cancelPayrollRequestMultiple` | Cancel or delete existing record |
| `POST` | `/PayrollApprovals/PayrollApprovalRouteData` | `getAdvanceSalaryRouteData` | Approval hierarchy and workflow route |
| `POST` | `/payrollReport/DownloadAdvanceSalaryReport` | `downloadAdvanceSalaryReport` | Download report or template file |

## Loan Requests
Endpoints count: **9**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/LoanRequest/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/LoanRequest/GetLoanBalanceData` | `getLoanBalanceData` | Fetch employee quota & balance calculations |
| `GET` | `/LoanRequest/GetLoanDropDownData` | `getLoanDropDownData` | Fetch lookup dropdown options |
| `POST` | `/LoanRequest/InsertLoanRequest` | `addloanRequest` | Create / Submit new record |
| `POST` | `/LoanRequest/MarkFlagLoanRequest` | `markFlagLoanRequest` | Core service endpoint |
| `POST` | `/LoanRequest/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/PayrollApprovals/CancelPayrollRequestMultiple` | `cancelPayrollRequestMultiple` | Cancel or delete existing record |
| `POST` | `/PayrollApprovals/PayrollApprovalRouteData` | `getLoanRouteData` | Approval hierarchy and workflow route |
| `POST` | `/payrollReport/DownloadLoanReport` | `downloadLoanReport` | Download report or template file |

## Loan Adjustments
Endpoints count: **9**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/LoanAdjustment/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/LoanAdjustment/GetAdjustmentDropDownData` | `getAdjustmentDropDownData` | Fetch lookup dropdown options |
| `GET` | `/LoanAdjustment/GetLoanDropDownData` | `getLoanDropDownData` | Fetch lookup dropdown options |
| `GET` | `/LoanAdjustment/GetMonthlyRepaymentAmount` | `getMonthlyRepaymentAmount` | Core service endpoint |
| `GET` | `/LoanAdjustment/GetPaymentExemptionDropDownData` | `getPaymentExemptionDropDownData` | Fetch lookup dropdown options |
| `POST` | `/LoanAdjustment/InsertPaymentExemption` | `addPaymentExemption` | Create / Submit new record |
| `POST` | `/LoanAdjustment/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/PayrollApprovals/CancelPayrollRequestMultiple` | `cancelPayrollRequestMultiple` | Cancel or delete existing record |
| `POST` | `/PayrollApprovals/PayrollApprovalRouteData` | `getPaymentExemptionRouteData` | Approval hierarchy and workflow route |

## Payroll Approvals
Endpoints count: **11**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PayrollApprovals/AddLoanRepaymentSchedule` | `addLoanRepaymentSchedule` | Create / Submit new record |
| `POST` | `/PayrollApprovals/ApproveRejectMultiplePayrollRequests` | `approveRejectMultiplePayrollRequests` | Core service endpoint |
| `GET` | `/PayrollApprovals/DownloadTaxAdjustmentDetailFile` | `downloadTaxAdjustmentDetailFile` | Download report or template file |
| `POST` | `/PayrollApprovals/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/PayrollApprovals/GetAdvanceSalaryHistoryData` | `getAdvanceSalaryHistoryData` | Core service endpoint |
| `POST` | `/PayrollApprovals/GetApprovalDetails` | `getApprovalDetails` | Core service endpoint |
| `POST` | `/PayrollApprovals/GetLoanBalanceData` | `getLoanBalanceData` | Fetch employee quota & balance calculations |
| `POST` | `/PayrollApprovals/PayrollApprovalRouteData` | `getPayrollApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/PayrollApprovals/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/payrollReport/DownloadAdvanceSalaryReport` | `downloadAdvanceSalaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadLoanReport` | `downloadPayrollApprovalsReport` | Download report or template file |

## Payroll Reports & Payslips
Endpoints count: **100**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `GET` | `/EssDashboard/ValidatePasswordForPayslip` | `validatePasswordForPayslip` | Core service endpoint |
| `POST` | `/PayrollReport/DownloadEXCELmanualOvertimeReport` | `downloadExcelmanualOvertimeReport` | Download report or template file |
| `POST` | `/PayrollReport/DownloadEXCELmanualOvertimeRequestReport` | `downloadExcelmanualOvertimeRequestReport` | Download report or template file |
| `POST` | `/PayrollReport/DownloadEXCELovertimePayoutReport` | `downloadExcelovertimePayoutReport` | Download report or template file |
| `POST` | `/PayrollReport/DownloadPDFmanualOvertimeReport` | `downloadPDFmanualOvertimeReport` | Download report or template file |
| `POST` | `/PayrollReport/DownloadPDFmanualOvertimeRequestReport` | `downloadPDFmanualOvertimeRequestReport` | Download report or template file |
| `POST` | `/PayrollReport/DownloadPDFovertimePayoutReport` | `downloadPDFovertimePayoutReport` | Download report or template file |
| `POST` | `/PayrollReport/FillReport` | `getSalaryHistoryReport` | Core service endpoint |
| `POST` | `/PayrollReport/GetShortAccessTimeAdjReport` | `getShortTimeAdjReport` | Core service endpoint |
| `POST` | `/payrollReport/DownloadAdvanceSalaryReport` | `downloadAdvanceSalaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadAllowanceReport` | `downloadPDFAllowanceReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadBonusReport` | `downloadBonusReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadDailyWagesByAttendance` | `downloadDailyWagesByAttendance` | Download report or template file |
| `POST` | `/payrollReport/DownloadDailyWagesSummary` | `downloadDailyWagesSummary` | Download report or template file |
| `POST` | `/payrollReport/DownloadDeductionReport` | `downloadDeductionReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadDeductionRequestReport` | `downloadDeductionRequestReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelAdvanceSalaryReport` | `downloadExcelAdvanceSalaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelAllowanceReport` | `downloadExcelAllowanceReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelAllowanceRequestReport` | `downloadExcelAllowanceRequestReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelBonusReport` | `downloadExcelBonusReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelDailyWagesByAttendance` | `downloadExcelDailyWagesByAttendance` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelDailyWagesSummary` | `downloadExcelDailyWagesSummary` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelDeductionReport` | `downloadEXCELDeductionReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelDeductionRequestReport` | `downloadEXCELDeductionRequestReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelEobiReport` | `downloadExcelEobiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelGratuityLedgerReport` | `downloadEXCELGratuityLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelGratuityReport` | `downloadExcelGratuityReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelLeaveEncashmentReport` | `downloadExcelLeaveEncashmentReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelLoanLedgerReport` | `downloadEXCELLoanLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelLoanReport` | `downloadExcelLoanReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelNetPayableReport` | `downloadEXCELNetPayableReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelOvertimeReport` | `downloadExcelOvertimeReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPFLedgerReport` | `downloadEXCELPFLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPayrollAnalysisReport` | `downloadExcelPDFPayrollAnalysisReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPayrollComparisonReport` | `downloadExcelPayrollComparisonReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPayrollSummaryReport` | `downloadExcelPDFPayrollSummaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPenaltyReport` | `downloadExcelPenaltyReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelPessiReport` | `downloadExcelPessiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelProvidentFundReport` | `downloadExcelProvidentFundReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelReimbursementReport` | `downloadEXCELReimbursementReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryAdviceReport` | `downloadEXCELSalaryAdviceReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryDistributionReport` | `downloadEXCELSalaryDistributionReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryHistoryReport` | `downloadExcelSalaryHistoryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryIncrementReport` | `downloadExcelSalaryIncrementReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryPayoutReport` | `downloadEXCELSalaryPayout` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalaryReport` | `downloadExcelSalaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSalarySheetReport` | `downloadExcelSalarySheetReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSandwichReport` | `downloadEXCELSandwichReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelSessiReport` | `downloadExcelSessiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelShortTimeAdjReport` | `downloadExcelShortTimeAdjReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelTaxliability` | `downloadExcelTaxliability` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelTaxreconciliation` | `downloadExcelTaxreconciliation` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelYearlyTaxReport` | `downloadEXCELYearlyTaxReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadExcelmanualovertimeanalysisReport` | `downloadExcelmanualovertimeanalysisReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadGratuityLedgerReport` | `downloadGratuityLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadGratutityReport` | `downloadGratutityReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadLoanLedgerReport` | `downloadLoanLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadLoanReport` | `downloadLoanReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadOvertimeReport` | `downloadOvertimeReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFAllowanceRequestReport` | `downloadPDFAllowanceRequestReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFEobiReport` | `downloadPDFEobiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFLeaveEncashmentReport` | `downloadLeaveEncashmentReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFNetPayableReport` | `downloadPDFNetPayableReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFPenaltyReport` | `downloadPenaltyReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFSalaryHistoryReport` | `downloadPDFSalaryHistoryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFSalaryIncrementReport` | `downloadPDFSalaryIncrementReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFSalaryReport` | `downloadPDFSalaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFSalarySheetReport` | `downloadPDFSalarySheetReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFShortTimeAdjReport` | `downloadPDFShortTimeAdjReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPDFmanualOvertimeanAlysisReport` | `downloadPDFmanualOvertimeanAlysisReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPFLedgerReport` | `downloadPFLedgerReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPFwithdrawalReport` | `downloadPFwithdrawalReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPayrollAnalysisReport` | `downloadPDFPayrollAnalysisReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPayrollComparisonReport` | `downloadPDFPayrollComparisonReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPayrollSummaryReport` | `downloadPayrollSummaryReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPayslipReport` | `downloadPayslipReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadPessiReport` | `downloadPDFPessiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadProvidentFundReport` | `downloadProvidentFundReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadProvidentFundReportMonthWise` | `downloadProvidentFundReportMonthWise` | Download report or template file |
| `POST` | `/payrollReport/DownloadReimbursementReport` | `downloadReimbursementReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSalaryAdviceChequePrintReport` | `downloadSalaryAdviceChequePrintReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSalaryAdviceReport` | `downloadSalaryAdviceReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSalaryDistributionReport` | `downloadSalaryDistributionReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSalaryPayoutReport` | `downloadSalaryPayoutReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSandwichReport` | `downloadSandwichReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadSessiReport` | `downloadPDFSessiReport` | Download report or template file |
| `POST` | `/payrollReport/DownloadTaxCertificate` | `downloadTaxCertificate` | Download report or template file |
| `POST` | `/payrollReport/DownloadTaxLiability` | `downloadTaxliability` | Download report or template file |
| `POST` | `/payrollReport/DownloadTaxReconciliation` | `downloadTaxReconciliation` | Download report or template file |
| `POST` | `/payrollReport/DownloadYearlyTaxReport` | `downloadYearlyTaxReport` | Download report or template file |
| `POST` | `/payrollReport/FillReport` | `getovertimePayoutReport` | Core service endpoint |
| `GET` | `/payrollReport/GetLoanDropDownData` | `getLoanDropDownData` | Fetch lookup dropdown options |
| `GET` | `/payrollReport/GetPayrollReportDropDownData` | `getPayrollReportDropDownData` | Fetch lookup dropdown options |
| `POST` | `/payrollReport/downloadEXCELIncrementDecrementReport` | `downloadEXCELIncrementDecrementReport` | Core service endpoint |
| `POST` | `/payrollReport/downloadExcelEmployeeFbrTaxSummaryReport` | `downloadExcelEmployeeFbrTaxSummaryReport` | Core service endpoint |
| `POST` | `/payrollReport/downloadExcelProvidentFundsReportMonthWise` | `downloadExcelProvidentFundsReportMonthWise` | Core service endpoint |
| `POST` | `/payrollReport/downloadExcelVPSReport` | `downloadExcelVPSReport` | Core service endpoint |
| `POST` | `/payrollReport/downloadPDFEmployeefbrTaxSummaryReport` | `downloadPDFEmployeeFbrTaxSummaryReport` | Core service endpoint |
| `POST` | `/payrollReport/downloadPDFIncrementDecrementReport` | `downloadPDFIncrementDecrementReport` | Core service endpoint |
| `POST` | `/payrollReport/downloadVPSReport` | `downloadVPSReport` | Core service endpoint |

## Payroll Setup
Endpoints count: **41**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PayrollSetup/CopyPayrollSetup` | `copyPayrollSetup` | Core service endpoint |
| `GET` | `/PayrollSetup/CreatePayrollSetup` | `createPayrollSetup` | Core service endpoint |
| `GET` | `/PayrollSetup/DeletePayrollSetup` | `deletePayrollSetup` | Cancel or delete existing record |
| `POST` | `/PayrollSetup/DownloadExcel` | `downloadExcel` | Download report or template file |
| `POST` | `/PayrollSetup/EmployeeDataForPayrollSetup` | `getEmployeeDataForPayrollSetup` | Core service endpoint |
| `POST` | `/PayrollSetup/EmployeeDataForSavePayrollSetup` | `getEmployeeDataForSavePayrollSetup` | Create / Submit new record |
| `GET` | `/PayrollSetup/GetAdvanceSalarySetting` | `getAdvanceSalarySetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetAutoDeductionDropDownData` | `getAutoDeductionDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetAutoDeuductionAttendanceFlag` | `getAutoDeductionAttendanceFlagsetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetAutoOverTimeSetting` | `getAutoOverTimeSetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetDeductions` | `getDeductions` | Core service endpoint |
| `GET` | `/PayrollSetup/GetGratuityById` | `getGratuityById` | Core service endpoint |
| `GET` | `/PayrollSetup/GetGratuityDropDownData` | `getGratuityDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetOverTimeDropDownData` | `getOverTimeDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetPFPolicy` | `getPFPolicy` | Core service endpoint |
| `GET` | `/PayrollSetup/GetPaySlipItemsDropDownData` | `getPaySlipItemsDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetPaySlipItemsSetting` | `getPaySlipItemsSetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetPayrollDropDownData` | `getPayrollSetupDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetPayrollOptionDropDownData` | `getPayrollOptionDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetPayrollOptionsSetting` | `getPayrollOptionsSetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetPayrollSetupCriteria` | `getPayrollSetupCriteria` | Core service endpoint |
| `GET` | `/PayrollSetup/GetPayrollSetupCriteriaDropdowns` | `getPayrollSetupCriteriaDropdowns` | Core service endpoint |
| `GET` | `/PayrollSetup/GetPolicyApplicableDropDownData` | `getPolicyApplicableDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetTaxRulesDropDownData` | `getTaxRulesDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PayrollSetup/GetTaxSetting` | `getTaxSetting` | Core service endpoint |
| `GET` | `/PayrollSetup/GetVPS` | `getVPS` | Core service endpoint |
| `POST` | `/PayrollSetup/InsertPayrollSetupMapping` | `insertPayrollSetupMapping` | Create / Submit new record |
| `POST` | `/PayrollSetup/UpdateAutoDeductionAttendanceFlagSettings` | `updateAutoDeductionAttendanceFlagSettingsDetail` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdateGratuityData` | `updateGratuityData` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdateOverTimeSettings` | `updateOverTimeSettingsDetail` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatePFPolicyOptions` | `updatePFPolicyOptions` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatePaySlipItems` | `updatePaySlipItems` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatePayrollOptions` | `updatePayrollOptions` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatePayrollSetupForEmployee` | `UpdatePayrollSetupForEmployee` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatePayrollSetupName` | `editPayrollSetupName` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdateRecurringDeductionById` | `UpdatePaySlipRecurringDeductionById` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdateTaxRules` | `updateTaxRules` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdateVPSOptions` | `updateVPSOptions` | Core service endpoint |
| `POST` | `/PayrollSetup/UpdatesTaxSlabs` | `updatesTaxSlabs` | Core service endpoint |
| `POST` | `/PayrollSetup/updateAdditionalSettingsData` | `updateAdditionalSettingsData` | Create / Submit new record |
| `POST` | `/PayrollSetup/updateAdvanceSalarySettings` | `updateAdvanceSalarySettingdetail` | Core service endpoint |

## Performance Evaluation
Endpoints count: **22**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PerformanceEvaluation/AddKpiRequest` | `addKpiRequestData` | Create / Submit new record |
| `POST` | `/PerformanceEvaluation/AddObjRequest` | `addObjRequestData` | Create / Submit new record |
| `POST` | `/PerformanceEvaluation/BulkModifyScore` | `bulkModifyScore` | Core service endpoint |
| `POST` | `/PerformanceEvaluation/CancelKpiEmployeeWise` | `cancelKpiEmployeeWise` | Cancel or delete existing record |
| `POST` | `/PerformanceEvaluation/CancelObjEmployeeWise` | `cancelObjEmployeeWise` | Cancel or delete existing record |
| `POST` | `/PerformanceEvaluation/DeleteKpiObjective` | `deleteKpiObjective` | Cancel or delete existing record |
| `POST` | `/PerformanceEvaluation/DeleteObjRequest` | `deleteObjRequestData` | Cancel or delete existing record |
| `POST` | `/PerformanceEvaluation/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/PerformanceEvaluation/GetKpiWriteSettings` | `getKpiWriteSettings` | Core service endpoint |
| `GET` | `/PerformanceEvaluation/GetPerformanceEvaluationData` | `getPerformanceEvaluationData` | Core service endpoint |
| `GET` | `/PerformanceEvaluation/GetPerformanceEvaluationDropDownData` | `getPerformanceEvaluationDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PerformanceEvaluation/GetPerformanceEvaluationEditData` | `getPerformanceEvaluationEditData` | Core service endpoint |
| `GET` | `/PerformanceEvaluation/GetWrapperData` | `getWrapperData` | Core service endpoint |
| `POST` | `/PerformanceEvaluation/PerformanceApprovalRouteData` | `getPerformanceApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/PerformanceEvaluation/SendEmailForReuqest` | `sendEmailForReuqest` | Trigger automated notification email |
| `GET` | `/PerformanceEvaluation/SendObjectiveKpiApproval` | `sendObjectiveKpiApprovals` | Trigger automated notification email |
| `GET` | `/PerformanceEvaluation/SendSectionObjectiveApprovals` | `sendSectionObjectiveApprovals` | Trigger automated notification email |
| `POST` | `/PerformanceEvaluation/UpdateObjRequest` | `updateObjRequestData` | Core service endpoint |
| `POST` | `/PerformanceEvaluation/UpdateScore` | `addData` | Core service endpoint |
| `POST` | `/PerformanceEvaluation/UpdateWrapperScore` | `addWrapperData` | Core service endpoint |
| `GET` | `/PerformanceEvaluation/ValidateDeadline` | `validateDeadline` | Core service endpoint |
| `POST` | `/PerformanceEvaluation/ValidatePerformance` | `validatePerformance` | Core service endpoint |

## Performance Approvals
Endpoints count: **8**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PerformanceApproval/ApprovedRejectLeave` | `approveRejectMultipleLeaveRequests` | Core service endpoint |
| `POST` | `/PerformanceApproval/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/PerformanceApproval/GetKpiDetailsData` | `getKpiDetailsData` | Core service endpoint |
| `GET` | `/PerformanceApproval/GetObjDetailsData` | `getObjDetailsData` | Core service endpoint |
| `GET` | `/PerformanceApproval/GetPerformanceApprovalDropDownData` | `getPerformanceApprovalDropDownData` | Fetch lookup dropdown options |
| `POST` | `/PerformanceApproval/PerformanceApprovalRouteData` | `getPerformanceApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/PerformanceApproval/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/PerformanceApproval/SendEmailForReuqest` | `sendEmailForReuqest` | Trigger automated notification email |

## Performance Reports
Endpoints count: **20**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PerformanceReport/DownloadPerformanceSetupViewReport` | `downloadPerformanceSetupViewReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadEvaluationHistoryReport` | `downloadPerformanceEvaluationHistoryReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadEvaluationReviewReport` | `downloadEvaluationReviewReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadEvaluationScoringReport` | `downloadPDFEvaluationScoringReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadEvaluationSummaryReport` | `downloadPerformanceEvaluationSummaryReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelEvaluationScoringReport` | `downloadExcelEvaluationScoringReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelEvaluationSummaryReport` | `downloadExcelPerformanceEvaluationSummaryReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelKPIStatusReport` | `downloadExcelKPIStatusReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelMatrixReport` | `downloadExcelMatrixReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelPerformanceEvaluationHistoryReport` | `downloadExcelPerformanceEvaluationHistoryReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelPerformanceEvaluationReport` | `downloadExcelPerformanceEvaluationReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelPerformanceReviewReport` | `downloadExcelPerformanceReviewReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadExcelPerformanceSummaryReport` | `downloadExcelPerformanceSummaryReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadMatrixReport` | `downloadPDFMatrixReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadPerformanceEvaluationReport` | `downloadPerformanceEvaluationReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadPerformanceKPIStatusReport` | `downloadPerformanceKPIStatusReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadPerformanceReviewReport` | `downloadPerformanceReviewReport` | Download report or template file |
| `POST` | `/performanceReport/DownloadPerformanceSummaryReport` | `downloadPerformanceSummaryReport` | Download report or template file |
| `POST` | `/performanceReport/FillReport` | `getMatrixReport` | Core service endpoint |
| `GET` | `/performanceReport/GetPerformanceDropDownData` | `getPerformanceDropDownData` | Fetch lookup dropdown options |

## Performance Setup
Endpoints count: **38**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/PerformanceSetup/AddKPI` | `addKPI` | Create / Submit new record |
| `POST` | `/PerformanceSetup/AddObjective` | `addObjective` | Create / Submit new record |
| `POST` | `/PerformanceSetup/AddSection` | `addSection` | Create / Submit new record |
| `POST` | `/PerformanceSetup/AddSubKPI` | `addSubKPI` | Create / Submit new record |
| `POST` | `/PerformanceSetup/ClonePerformanceSetup` | `savePerformanceCloneSetup` | Core service endpoint |
| `GET` | `/PerformanceSetup/CreatePeformanceSetup` | `createPerformanceSetup` | Core service endpoint |
| `POST` | `/PerformanceSetup/DeleteKPI` | `deleteKPI` | Cancel or delete existing record |
| `POST` | `/PerformanceSetup/DeleteObjective` | `deleteObjective` | Cancel or delete existing record |
| `GET` | `/PerformanceSetup/DeletePerformanceSetup` | `deletePerformanceSetup` | Cancel or delete existing record |
| `POST` | `/PerformanceSetup/DeleteSection` | `deleteSection` | Cancel or delete existing record |
| `POST` | `/PerformanceSetup/DeleteSubKPI` | `deleteSubKPI` | Cancel or delete existing record |
| `GET` | `/PerformanceSetup/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/PerformanceSetup/FillKpiDropDown` | `FillKpiDropDown` | Fetch lookup dropdown options |
| `GET` | `/PerformanceSetup/FillObjKpiGrid` | `FillObjKpiGrid` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetDefaultKPIChoicesDropDownData` | `getDefaultKPIDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PerformanceSetup/GetKpiData` | `ViewKpiData` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetObjective` | `viewObjective` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetPerformanceDropDownData` | `getPeformanceSetupDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PerformanceSetup/GetPerformanceOptionsSetting` | `getPerformanceOptionSetting` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetPerformanceSettingData` | `getPerformanceSettingData` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetPerformanceSettingDropDownData` | `getPerformanceDropDownData` | Fetch lookup dropdown options |
| `GET` | `/PerformanceSetup/GetPerformanceSetupInformation` | `getPerformanceInformation` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetPerformanceTemplateData` | `getPerformanceTempalteData` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetPerformanceTemplateSetting` | `getPerformanceTemplateSetting` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetRaiseSuggestionPolicyData` | `getRaiseSuggestionPolicyData` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetSection` | `viewSection` | Core service endpoint |
| `GET` | `/PerformanceSetup/GetSubKpiData` | `ViewSubKpiData` | Core service endpoint |
| `POST` | `/PerformanceSetup/InsertPeformanceSetup` | `InsertPerformanceSetup` | Create / Submit new record |
| `POST` | `/PerformanceSetup/InsertSetting` | `addSetting` | Create / Submit new record |
| `POST` | `/PerformanceSetup/IsActivePerformanceSetup` | `IsActivePerformanceSetup` | Core service endpoint |
| `POST` | `/PerformanceSetup/SaveandUpdateEvaluationGuideline` | `saveUpdateEvaluationGuidelines` | Create / Submit new record |
| `POST` | `/PerformanceSetup/SaveandUpdatePerformanceSetup` | `saveUpdatePerformanceSetup` | Create / Submit new record |
| `POST` | `/PerformanceSetup/UpdateKPI` | `updateKPI` | Core service endpoint |
| `POST` | `/PerformanceSetup/UpdateObjective` | `updateObjective` | Core service endpoint |
| `POST` | `/PerformanceSetup/UpdatePerformanceInformation` | `updatePerformanceInformation` | Core service endpoint |
| `POST` | `/PerformanceSetup/UpdatePerformanceOptions` | `updatePerformanceOptions` | Core service endpoint |
| `POST` | `/PerformanceSetup/UpdateSection` | `updateSection` | Core service endpoint |
| `POST` | `/PerformanceSetup/UpdateSubKPI` | `UpdateSubKPI` | Core service endpoint |

## Recruitment Approvals
Endpoints count: **6**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/RecruitmentApprovals/ApproveRejectRecruitmentMultiple` | `approveRejectRecruitmentMultiple` | Core service endpoint |
| `GET` | `/RecruitmentApprovals/DownloadJobRequestAttachment` | `downloadJobRequestAttachment` | Download report or template file |
| `POST` | `/RecruitmentApprovals/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/RecruitmentApprovals/GetApprovalDetails` | `getApprovalDetails` | Core service endpoint |
| `POST` | `/RecruitmentApprovals/GetRecruitmentApprovalRouteData` | `getRecruitmentApprovalRouteData` | Approval hierarchy and workflow route |
| `POST` | `/RecruitmentApprovals/SendEmail` | `sendEmail` | Trigger automated notification email |

## Recruitment Reports
Endpoints count: **16**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/RecruitmentReport/DownloadEvaluationHistory` | `downloadPDFEvaluationHistoryReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadExcelJobPostViewReport` | `downloadExcelJobPostViewtReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadExcelJobRequestReport` | `downloadExcelJobRequesttReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFCandidateReport` | `downloadPDFCandidateReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobInterviewsReport` | `downloadPDFJobInterviewsReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobPostAnalysisReport` | `downloadPDFJobPostAnalysisReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobPostReport` | `downloadPDFJobPostReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobPostViewReport` | `downloadPDFjobpostViewReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobRequestReport` | `downloadPDFJobRequesttReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFJobRequestViewReport` | `downloadPDFJobRequestViewReport` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFRecruitmentActivity` | `downloadPDFRecruitmentActivity` | Download report or template file |
| `POST` | `/RecruitmentReport/DownloadPDFjobpostActivityReport` | `downloadPDFjobpostActivityReport` | Download report or template file |
| `POST` | `/RecruitmentReport/FillReport` | `getEmployeeRecruitmentActivity` | Core service endpoint |
| `POST` | `/RecruitmentReport/GetRecruitmentApprovalRouteData` | `getJobRouteData` | Approval hierarchy and workflow route |
| `GET` | `/RecruitmentReport/GetRecruitmentReportDropDownData` | `getRecruitmentReportDropDownData` | Fetch lookup dropdown options |
| `GET` | `/RecruitmentReport/SendEmailResumeAttachment` | `sendEmailResumeAttachment` | Trigger automated notification email |

## Employee Management
Endpoints count: **67**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/Common/DownloadCustomFieldTemplate` | `downloadCustomFieldTemplate` | Download report or template file |
| `GET` | `/Common/GetJobCandidateDropDownData` | `getJobCandidateDropDownData` | Fetch lookup dropdown options |
| `POST` | `/Employee/AddEmployeeInRosters` | `addEmployeeInRosters` | Create / Submit new record |
| `POST` | `/Employee/DeleteEmployee` | `deleteEmployeeData` | Cancel or delete existing record |
| `POST` | `/Employee/DeleteEmployeeAsset` | `deleteAsset` | Cancel or delete existing record |
| `POST` | `/Employee/DeleteEmployeeDependent` | `deleteDependent` | Cancel or delete existing record |
| `GET` | `/Employee/DownloadEmployeeAssetTemplate` | `downloadEmployeeAssetTemplate` | Download report or template file |
| `GET` | `/Employee/DownloadEmployeeDependentTemplate` | `downloadEmployeeDependentTemplate` | Download report or template file |
| `GET` | `/Employee/DownloadEmployeeDocument` | `downloadEmployeeDocument` | Download report or template file |
| `GET` | `/Employee/DownloadEmployeeEducationTemplate` | `downloadEmployeeEducationTemplate` | Download report or template file |
| `GET` | `/Employee/DownloadEmployeeTemplate` | `downloadEmployeeTemplate` | Download report or template file |
| `GET` | `/Employee/DownloadEmployeeWorkHistoryTemplate` | `downloadEmployeeWorkHistoryTemplate` | Download report or template file |
| `POST` | `/Employee/EmployeeDataForInactiveManager` | `getEmployeeDataForInactiveManager` | Core service endpoint |
| `POST` | `/Employee/ExportEmployeeData` | `exportEmployeeData` | Core service endpoint |
| `GET` | `/Employee/FillEmployeeDocumentGrid` | `getemployeeDocumentGridView` | Core service endpoint |
| `POST` | `/Employee/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/Employee/GetCandidateDetails` | `getCandidateDetails` | Core service endpoint |
| `GET` | `/Employee/GetEmployeeAdditionalDropDownData` | `getEmployeeAdditionalDropDownData` | Create / Submit new record |
| `GET` | `/Employee/GetEmployeeAssetDropDownData` | `getEmployeeAssetDropDown` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetEmployeeAssets` | `getEmployeeAssets` | Core service endpoint |
| `GET` | `/Employee/GetEmployeeCompanyDropDownData` | `getEmployeeCompanyDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetEmployeeData` | `getEmployeeData` | Core service endpoint |
| `GET` | `/Employee/GetEmployeeDataAgainstCNIC` | `getEmployeeDataAgainstCNIC` | Core service endpoint |
| `GET` | `/Employee/GetEmployeeDependents` | `getEmployeeDependents` | Core service endpoint |
| `GET` | `/Employee/GetEmployeeDocumentDropDownData` | `getEmployeeDocumentDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetEmployeeExitDropDownData` | `getEmployeeExitDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetEmployeeGeneralInfoDropDownData` | `getEmployeeGeneralInfoDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetEmployeeSuccessiveSchedule` | `getEmployeeSuccessiveSchedule` | Core service endpoint |
| `GET` | `/Employee/GetPositionDropDownData` | `getPositionDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Employee/GetReHireReportDropDownData` | `getReHireReportDropDownData` | Fetch lookup dropdown options |
| `POST` | `/Employee/InsertEmployee` | `addEmployee` | Create / Submit new record |
| `POST` | `/Employee/InsertEmployeeAsset` | `addEmployeeAsset` | Create / Submit new record |
| `POST` | `/Employee/InsertEmployeeDependent` | `addEmployeeDependent` | Create / Submit new record |
| `POST` | `/Employee/SaveCustomFieldFromExcelSheet` | `saveExcelSheetDataForCustomField` | Create / Submit new record |
| `POST` | `/Employee/SaveEmployeeAssetFromExcelSheet` | `saveExcelSheetDataForEmployeeAsset` | Create / Submit new record |
| `POST` | `/Employee/SaveEmployeeDependentFromExcelSheet` | `saveExcelSheetDataForEmployeeDependent` | Create / Submit new record |
| `POST` | `/Employee/SaveEmployeeEducationFromExcelSheet` | `saveExcelSheetDataForEmployeeEducation` | Create / Submit new record |
| `POST` | `/Employee/SaveEmployeeFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/Employee/SaveEmployeeWorkHistoryFromExcelSheet` | `saveExcelSheetDataForEmployeeWorkHistory` | Create / Submit new record |
| `POST` | `/Employee/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/Employee/SendEmailToMultipleEmployees` | `sendEmailToMultipleEmployees` | Trigger automated notification email |
| `POST` | `/Employee/StoreRehireEmployeePreviousData` | `storeRehireEmployeePreviousData` | Core service endpoint |
| `POST` | `/Employee/UpdateDepartmentStationHead` | `UpdateDepartmentStationHead` | Core service endpoint |
| `POST` | `/Employee/UpdateEmployee` | `updateEmployee` | Core service endpoint |
| `POST` | `/Employee/UpdateEmployeeAsset` | `updateEmployeeAsset` | Core service endpoint |
| `POST` | `/Employee/UpdateEmployeeDependent` | `updateEmployeeDependent` | Core service endpoint |
| `POST` | `/Employee/UpdateMangerForEmployee` | `UpdateMangerForEmployee` | Core service endpoint |
| `POST` | `/Employee/UpdateUserPasswordFromChangePasswod` | `updatePasswordFromChangePassword` | Core service endpoint |
| `POST` | `/Employee/ValidateEmployeeLimit` | `validateEmployeeLimit` | Core service endpoint |
| `POST` | `/Employee/unblockUser` | `unblockUser` | Core service endpoint |
| `POST` | `/employee/EmployeeWhitelist` | `employeeWhitelist` | Core service endpoint |
| `POST` | `/employee/FillGridAllowance` | `fillGridAllowance` | Grid pagination and search filter |
| `POST` | `/employee/FillGridDeduction` | `fillGridDeduction` | Grid pagination and search filter |
| `GET` | `/employee/GetCurrencyDropDownData` | `getCurrencyDropDownData` | Fetch lookup dropdown options |
| `GET` | `/employee/GetEmployeeInfoField` | `getEmployeeInfoField` | Core service endpoint |
| `GET` | `/employee/GetMonthlySalary` | `getMonthlySalary` | Core service endpoint |
| `GET` | `/employee/GetOvertTimeRateTypeDropDownData` | `getOvertTimeRateTypeDropDownData` | Fetch lookup dropdown options |
| `GET` | `/employee/GetPaySlipItemsDropDownData` | `getReccurringDropDownData` | Fetch lookup dropdown options |
| `GET` | `/employee/GetPayrollDropDownData` | `getPayrollSetupDropDownData` | Fetch lookup dropdown options |
| `GET` | `/employee/GetTaxSetting` | `getTaxSetting` | Core service endpoint |
| `POST` | `/employee/InsertRecurringAllowance` | `addRecurringAllowance` | Create / Submit new record |
| `POST` | `/employee/InsertRecurringDeduction` | `addRecurringDeduction` | Create / Submit new record |
| `POST` | `/employee/UpdateMonthlySalary` | `updateMonthlySalary` | Core service endpoint |
| `POST` | `/employee/ValidateEmployeePositionRequest` | `validateEmployeePositionRequest` | Core service endpoint |
| `POST` | `/employee/ValidateEmployeeRequest` | `validateEmployeeRequest` | Core service endpoint |
| `POST` | `/employee/ValidateEmployeeRequestCnic` | `validateEmployeeRequestCnic` | Core service endpoint |
| `POST` | `/employee/ValidateEmployeeRequestForPass` | `validateEmployeeRequestForPass` | Core service endpoint |

## Employee Approvals
Endpoints count: **14**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/EmployeeApprovals/ApproveRejectEmployee` | `approveRejectEmployee` | Core service endpoint |
| `POST` | `/EmployeeApprovals/ApproveRejectMultipleEmployeeRequests` | `approveRejectMultipleEmployeeRequests` | Core service endpoint |
| `GET` | `/EmployeeApprovals/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `GET` | `/EmployeeApprovals/DownloadEmployeeDocument` | `downloadEmployeeDocument` | Download report or template file |
| `GET` | `/EmployeeApprovals/DownloadEmployeeProfileDocument` | `downloadEmployeeProfileDocument` | Download report or template file |
| `POST` | `/EmployeeApprovals/EmployeeDataForInactiveManager` | `getEmployeeDataForInactiveManager` | Core service endpoint |
| `POST` | `/EmployeeApprovals/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/EmployeeApprovals/GetApprovalDetails` | `getApprovalDetails` | Core service endpoint |
| `POST` | `/EmployeeApprovals/GetEmployeeApprovalRouteData` | `getEmployeeApprovalRouteData` | Approval hierarchy and workflow route |
| `GET` | `/EmployeeApprovals/GetEmployeeGeneralInfoDropDownData` | `getEmployeeGeneralInfoDropDownData` | Fetch lookup dropdown options |
| `GET` | `/EmployeeApprovals/GetEmployeePrefixDropDownData` | `getEmployeePrefixDropDownData` | Fetch lookup dropdown options |
| `POST` | `/EmployeeApprovals/IsLastEmployeeForApproval` | `IsLastEmployeeForApproval` | Core service endpoint |
| `POST` | `/EmployeeApprovals/SendEmail` | `sendEmail` | Trigger automated notification email |
| `POST` | `/EmployeeApprovals/UpdateMangerForEmployee` | `UpdateMangerForEmployee` | Core service endpoint |

## Organization Holidays
Endpoints count: **4**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/Holiday/DeleteHoliday` | `deleteHoliday` | Cancel or delete existing record |
| `GET` | `/Holiday/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/Holiday/InsertHoliday` | `addHoliday` | Create / Submit new record |
| `POST` | `/Holiday/updateHoliday` | `updateHoliday` | Core service endpoint |

## Organization Gazetted Holidays
Endpoints count: **6**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/GazzettedHoliday/DeleteGazzettedHoliday` | `deleteGazzettedHoliday` | Cancel or delete existing record |
| `GET` | `/GazzettedHoliday/DownloadGazettedHolidayTemplate` | `downloadGazettedHolidayTemplate` | Download report or template file |
| `GET` | `/GazzettedHoliday/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `POST` | `/GazzettedHoliday/InsertExemptGazettedHolidayFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/GazzettedHoliday/InsertGazzettedHoliday` | `addGazzettedHoliday` | Create / Submit new record |
| `POST` | `/GazzettedHoliday/UpdateGazzettedHoliday` | `updateGazzettedHoliday` | Core service endpoint |

## Organization Departments
Endpoints count: **7**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/Department/ActiveInActiveDepartment` | `ActiveInActiveDepartment` | Core service endpoint |
| `GET` | `/Department/DownloadDepartmentTemplate` | `downloadDepartmentTemplate` | Download report or template file |
| `GET` | `/Department/FillGrid` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/Department/GetDepartmentHeadDropDownData` | `getDepartmentHeadDropDownData` | Fetch lookup dropdown options |
| `POST` | `/Department/InsertDepartment` | `addDepartment` | Create / Submit new record |
| `POST` | `/Department/SaveDepartmentFromExcelSheet` | `saveExcelSheetData` | Create / Submit new record |
| `POST` | `/Department/UpdateDepartment` | `updateDepartment` | Core service endpoint |

## Organization Closing
Endpoints count: **5**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/DayClose/FillGridCloseday` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/DayClose/GetdayDropDownData` | `getdayCloseDropDownData` | Fetch lookup dropdown options |
| `POST` | `/DayClose/InsertdayClose` | `adddayClose` | Create / Submit new record |
| `POST` | `/DayClose/InsertprocessOvertime` | `addProcessOvertime` | Create / Submit new record |
| `POST` | `/DayClose/RollBackCloseDay` | `rollBackCloseDay` | Core service endpoint |

## Organization Month Close
Endpoints count: **4**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/MonthClose/FillGridCloseMonth` | `fillGrid` | Grid pagination and search filter |
| `GET` | `/MonthClose/GetMonthDropDownData` | `getmonthCloseDropDownData` | Fetch lookup dropdown options |
| `POST` | `/MonthClose/InsertMonthClose` | `addMonthClose` | Create / Submit new record |
| `POST` | `/MonthClose/RollBackCloseMonth` | `rollBackCloseMonth` | Core service endpoint |

## System Logs
Endpoints count: **5**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/SystemLogs/FillGridForDataLog` | `getDataForDataLog` | Grid pagination and search filter |
| `POST` | `/SystemLogs/FillGridForExceptionLog` | `getDataForExceptionLog` | Grid pagination and search filter |
| `POST` | `/SystemLogs/FillGridForUserLastLogin` | `getDataForUserLastLogin` | Grid pagination and search filter |
| `GET` | `/SystemLogs/GetSystemLogDropDownData` | `getSystemLogDropDownData` | Fetch lookup dropdown options |
| `POST` | `/SystemLogs/InsertLogBeforLoggingOut` | `InsertLogBeforLoggingOut` | Create / Submit new record |

## Dashboard & ESS
Endpoints count: **79**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `GET` | `/EssDashboard/DownloadAttachment` | `downloadAttachment` | Download report or template file |
| `GET` | `/EssDashboard/DownloadCompanyAbsentDaysData` | `downloadCompanyAbsentDaysData` | Download report or template file |
| `POST` | `/EssDashboard/DownloadOrganoChartPdf` | `downloadOrganoChartPdf` | Download report or template file |
| `GET` | `/EssDashboard/DownloadTemplateDocument` | `downloadTrainingTemplateDocument` | Download report or template file |
| `POST` | `/EssDashboard/DownloadTrendsChartExcel` | `downloadExcel` | Download report or template file |
| `GET` | `/EssDashboard/GetAbsentDashBoardData` | `getAbsentDashBoard` | Absent deduction days report |
| `GET` | `/EssDashboard/GetApprovelsDashBoardData` | `getApprovelsDashBoard` | Core service endpoint |
| `GET` | `/EssDashboard/GetAttendanceDataForDashboard` | `getAttendanceDataForDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/GetAttendanceFlagSummaryData` | `getAttendanceFlagSummaryData` | Monthly calendar attendance flag summary |
| `GET` | `/EssDashboard/GetAttendanceStationDeptWiseDashBoard` | `getAttendanceStationDeptWiseDashBoard` | Core service endpoint |
| `GET` | `/EssDashboard/GetAttendanceTrend` | `getAttendanceTrend` | Core service endpoint |
| `GET` | `/EssDashboard/GetAutoRemindersData` | `getAutoRemindersData` | Core service endpoint |
| `GET` | `/EssDashboard/GetBirthdayAnniversarryInfo` | `getBirthdayAnniversarryInfo` | Core service endpoint |
| `GET` | `/EssDashboard/GetCompanyAbsentDaysData` | `GetCompanyAbsentDaysData` | Absent deduction days report |
| `GET` | `/EssDashboard/GetCompanyAttendanceSummaryData` | `getAttendanceSummaryData` | Core service endpoint |
| `GET` | `/EssDashboard/GetCompanyEmployeeAttendanceActivityData` | `getAttendanceActivityData` | Core service endpoint |
| `GET` | `/EssDashboard/GetCompanyMissingAttendanceData` | `getMissingAttendanceData` | Core service endpoint |
| `GET` | `/EssDashboard/GetCompanyQuickViewData` | `getQuickViewData` | Core service endpoint |
| `GET` | `/EssDashboard/GetDashBoardData` | `getDashboardData` | Core service endpoint |
| `GET` | `/EssDashboard/GetDepartmentWise` | `getDepartmentWise` | Core service endpoint |
| `GET` | `/EssDashboard/GetDesignationWise` | `getDesignationWise` | Core service endpoint |
| `GET` | `/EssDashboard/GetEmployeeKPIData` | `getEmployeeKPIData` | Core service endpoint |
| `POST` | `/EssDashboard/GetEmployeeMatricesDashboardData` | `getEmployeeMatricesDashboardData` | Core service endpoint |
| `GET` | `/EssDashboard/GetEmployeeTrendsDashboardData` | `getResignEmployeeTrend` | Core service endpoint |
| `GET` | `/EssDashboard/GetEmployeesBySalaries` | `getEmployeesBySalaries` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardAgentData` | `getHelpDeskDashboardAgentData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardCategoryData` | `getHelpDeskDashboardCategoryData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardData` | `getHelpDeskDashboardData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardDepartmentData` | `getHelpDeskDashboardDepartmentData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardEmpGroupData` | `getHelpDeskDashboardEmpGroupData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardStationData` | `getHelpDeskDashboardStationData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardSubDeptData` | `getHelpDeskDashboardSubDeptData` | Core service endpoint |
| `POST` | `/EssDashboard/GetHelpDeskDashboardTypeData` | `getHelpDeskDashboardTypeData` | Core service endpoint |
| `GET` | `/EssDashboard/GetHiring` | `getHiring` | Core service endpoint |
| `GET` | `/EssDashboard/GetJobPost` | `getJobPost` | Core service endpoint |
| `GET` | `/EssDashboard/GetLastSyncTime` | `getLastSyncTime` | Core service endpoint |
| `GET` | `/EssDashboard/GetLeaveSummaryDashboardData` | `getLeaveSummaryDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/GetLeavesTrend` | `getLeavesTrend` | Core service endpoint |
| `GET` | `/EssDashboard/GetMissingEntryDashBoardData` | `getMissingEntryDashBoard` | Core service endpoint |
| `GET` | `/EssDashboard/GetMonthlySalary` | `getMonthlySalary` | Core service endpoint |
| `GET` | `/EssDashboard/GetORGChartData` | `getOrgChart` | Core service endpoint |
| `GET` | `/EssDashboard/GetPayrollTrend` | `getPayrollTrend` | Core service endpoint |
| `GET` | `/EssDashboard/GetPendingEvaluation` | `getPendingEvaluation` | Core service endpoint |
| `GET` | `/EssDashboard/GetPendingJobRequest` | `getPendingJobRequest` | Core service endpoint |
| `GET` | `/EssDashboard/GetRequestsDashBoardData` | `getRequestsDashBoard` | Core service endpoint |
| `GET` | `/EssDashboard/GetSalaryBreakdown` | `getSalaryBreakdown` | Core service endpoint |
| `GET` | `/EssDashboard/GetStationWise` | `getStationWise` | Core service endpoint |
| `GET` | `/EssDashboard/GetStatistics` | `getStatistics` | Core service endpoint |
| `GET` | `/EssDashboard/GetTodaysInterview` | `getTodaysInterview` | Core service endpoint |
| `GET` | `/EssDashboard/GetTopDepartments` | `getTopDepartments` | Core service endpoint |
| `GET` | `/EssDashboard/GetTopDesignations` | `getTopDesignations` | Core service endpoint |
| `GET` | `/EssDashboard/GetTopStations` | `getTopStations` | Core service endpoint |
| `GET` | `/EssDashboard/GetTrainingData` | `getTrainingData` | Core service endpoint |
| `GET` | `/EssDashboard/GetTrainingDataModal` | `getTrainingDataModal` | Core service endpoint |
| `GET` | `/EssDashboard/GetTrainingFeedbackDataForTile` | `getTrainingFeedbackDataForTile` | Core service endpoint |
| `GET` | `/EssDashboard/GetUPComingInterview` | `getUPComingInterview` | Core service endpoint |
| `GET` | `/EssDashboard/GetYearlySalary` | `getYearlySalary` | Core service endpoint |
| `POST` | `/EssDashboard/InsertPasswordProtectedSettings` | `InsertPasswordProtectedSettings` | Create / Submit new record |
| `POST` | `/EssDashboard/SaveDashboardSettings` | `saveDashboardSettings` | Create / Submit new record |
| `POST` | `/EssDashboard/SendAbsentDaysEmail` | `sendAbsentDaysEmail` | Trigger automated notification email |
| `POST` | `/EssDashboard/SendMissingAttendanceEmail` | `sendMissingAttendanceEmail` | Trigger automated notification email |
| `POST` | `/EssDashboard/UndoVote` | `UndoVote` | Core service endpoint |
| `POST` | `/EssDashboard/UpdateAbsentDaysCount` | `updateAbsentDaysCount` | Absent deduction days report |
| `POST` | `/EssDashboard/UpdateImageContent` | `UpdateImageContent` | Core service endpoint |
| `POST` | `/EssDashboard/UpdateMissingAttendanceCount` | `updateMissingAttendanceCount` | Core service endpoint |
| `POST` | `/EssDashboard/UpdateVote` | `UpdateVote` | Core service endpoint |
| `GET` | `/EssDashboard/ValidatePasswordForPayslip` | `validatePasswordForPayslip` | Core service endpoint |
| `GET` | `/EssDashboard/getAttendanceSummaryDashBoardData` | `getAttendanceSummaryDashBoard` | Core service endpoint |
| `GET` | `/EssDashboard/getDeskBookingDashboardData` | `getDeskBookingDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/getEmployeePaySlipDashboardData` | `getEmployeePaySlipDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/getHRPoliciesDashboardData` | `getHRPoliciesDashboard` | Core service endpoint |
| `POST` | `/EssDashboard/getHelpDeskTicketsData` | `getHelpDeskTicketsData` | Core service endpoint |
| `GET` | `/EssDashboard/getMyManagersDashboardData` | `getMyManagersDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/getMyTeamDashboardData` | `getMyTeamDashboard` | Core service endpoint |
| `GET` | `/EssDashboard/getNewsDashboardData` | `getNewsDashboard` | Core service endpoint |
| `POST` | `/EssDashboard/getPollPopup` | `getPollPopup` | Core service endpoint |
| `POST` | `/EssDashboard/getPollsData` | `getPollsData` | Core service endpoint |
| `POST` | `/LeaveQuota/InsertLeaveQuoata` | `addLeaveQuota` | Create / Submit new record |
| `POST` | `/LeaveQuota/UpdateLeaveQuoata` | `updateLeaveQuota` | Core service endpoint |

## Notifications & Alerts
Endpoints count: **6**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/AutomatedAlerts/InsertNotificationForAutomatedAlert` | `InsertNotificationForAutomatedAlert` | Create / Submit new record |
| `POST` | `/FCMNotifications/SendFCMNotification` | `SendFCMNotification` | Trigger automated notification email |
| `GET` | `/Notification/GetAllNotification` | `getAllNotifications` | Core service endpoint |
| `GET` | `/Notification/GetNotification` | `getNotifications` | Core service endpoint |
| `POST` | `/Notification/MarkNotificationRead` | `markNotificationRead` | Core service endpoint |
| `POST` | `/Notification/MarkNotified` | `markNotified` | Core service endpoint |

## Auth & Account
Endpoints count: **10**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/ForgetPassword/SendPasswordLink` | `sendPasswordLink` | Trigger automated notification email |
| `GET` | `/User/Activate?para=` | `userVerification` | Core service endpoint |
| `POST` | `/User/CheckTokenExpiry` | `checkTokenExpiry` | Validate token expiration against timezone |
| `POST` | `/User/GetCompanyNameandLogoURL` | `getCompanyNameandLogoURL` | Core service endpoint |
| `POST` | `/User/Login` | `userLogin` | Authenticate user and issue session token |
| `GET` | `/User/Recover/?email=` | `accountRecover` | Core service endpoint |
| `POST` | `/User/ResendOTP` | `resendOTP` | Core service endpoint |
| `GET` | `/User/ResetPassword?para=` | `resetPassword` | Core service endpoint |
| `POST` | `/User/UpdateAppVersion` | `updateAppVersion` | Core service endpoint |
| `POST` | `/User/VerifyOTP` | `verifyOTP` | Core service endpoint |

## Common & Shared
Endpoints count: **18**

| Method | Endpoint | Service Function | Description / Notes |
|:-------|:---------|:-----------------|:--------------------|
| `POST` | `/Common/CancelEmployeeRequestMultiple` | `cancelEmployeeRequestMultiple` | Cancel or delete existing record |
| `POST` | `/Common/CancelPayrollRequestMultiple` | `cancelPayrollRequestMultiple` | Cancel or delete existing record |
| `POST` | `/Common/DownloadGridPdf` | `downloadGridPdf` | Download report or template file |
| `GET` | `/Common/GetAttendanceRequestDropDownData` | `GetAttendanceRequestDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Common/GetCommonDropDownData` | `getCommonDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Common/GetCustomRequestData` | `getCustomRequestData` | Core service endpoint |
| `GET` | `/Common/GetEmployeeAdditionalDropDownData` | `getEmployeeAdditionalDropDownData` | Create / Submit new record |
| `POST` | `/Common/GetEmployeeApprovalRouteData` | `getEmployeeProfileRouteData` | Approval hierarchy and workflow route |
| `GET` | `/Common/GetEmployeeAttendanceDropDownData` | `getEmployeeAttendanceDetailDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Common/GetEmployeeCompanyDropDownData` | `getEmployeeCompanyDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Common/GetPerformanceSettingDropDownData` | `GetPerformanceSettingDropDownData` | Fetch lookup dropdown options |
| `GET` | `/Common/GetScheduleDropDownData` | `getScheduleDropDownData` | Fetch lookup dropdown options |
| `POST` | `/Common/MarkFlag` | `flagMark` | Core service endpoint |
| `POST` | `/Common/PayrollApprovalRouteData` | `getEmployeePayslipRouteData` | Approval hierarchy and workflow route |
| `POST` | `/Common/SendPayrollExcelEmail` | `sendPayrollExcelEmail` | Trigger automated notification email |
| `POST` | `/FCMNotifications/SendFCMNotification` | `SendFCMNotification` | Trigger automated notification email |
| `GET` | `/common/CheckDocumentSizeClientWise` | `CheckDocumentSizeClientWise` | Core service endpoint |
| `GET` | `/common/GetLeaveTypeDropDownData` | `getLeaveTypeDropDownData` | Fetch lookup dropdown options |

# Epic 08 - Staff Enhancements

## Status

- Epic status: `done`
- Priority: `medium`
- Completed: 2026-03-08

## Muc tieu

Hoan thien trai nghiem nhan vien sau khi da co nen tang scheduling va staff agent:

- Leave request voi approval flow
- Attendance tracking (check-in/check-out)
- Push notification qua WebSocket (nhac ca, deadline swap)
- Shift conflict detection tu dong
- KB content helper cho admin upload SOP/policy

## Hien trang

- Da co: ca lam (WorkShift), dang ky ca (StaffSchedule), swap ca (ShiftSwap), staff agent chat
- Da co: Redis va WebSocket infrastructure trong backend
- KB tags filter da hoat dong, nhung noi dung KB thuc su con trong
- Chua co: nghi phep, cham cong, notification push, conflict detection

## TODO lon

- [x] Xay leave request subsystem
- [x] Xay attendance tracking
- [x] Implement push notification qua WebSocket/SSE
- [x] Implement shift conflict detection
- [x] Tao KB content upload helper cho staff docs

## TODO nho

### 1. Leave Request

- [x] Tao model `LeaveRequest` — `backend/app/models/leave_request.py`
- [x] Tao Alembic migration `g2h3i4j5k6l7_add_leave_requests_and_attendance.py`
- [x] Enums: `LeaveType` (annual, sick, personal, unpaid), `LeaveStatus`
- [x] Endpoint `POST /api/v1/staff/leave-requests`
- [x] Endpoint `GET /api/v1/staff/leave-requests`
- [x] Endpoint `DELETE /api/v1/staff/leave-requests/{id}` (cancel)
- [x] Endpoint `GET /api/v1/admin/leave-requests`
- [x] Endpoint `PATCH /api/v1/admin/leave-requests/{id}`
- [x] Frontend: `LeaveRequestView.vue`
- [x] Frontend: `LeaveRequestManagementView.vue`
- [x] Sidebar entry: "Don nghi phep" trong nhom Staff; "Quan ly nghi phep" trong Settings > Quan tri
- [x] Tool `get_my_leave_requests` trong staff_tools.py

### 2. Attendance Tracking

- [x] Tao model `AttendanceLog` — `backend/app/models/attendance_log.py`
- [x] Migration chung voi leave_request
- [x] Endpoint `POST /api/v1/staff/attendance/check-in`
- [x] Endpoint `POST /api/v1/staff/attendance/check-out`
- [x] Endpoint `GET /api/v1/staff/attendance`
- [x] Endpoint `GET /api/v1/staff/attendance/status`
- [x] Endpoint `GET /api/v1/admin/attendance`
- [x] Logic: auto detect shift dang active va gan shift_id
- [x] Frontend: `AttendanceView.vue` — dong ho dem gio, nut check-in/out
- [x] Tool `get_my_attendance` trong staff_tools.py

### 3. Push Notification (WebSocket)

- [x] `backend/app/core/notification_ws.py` — NotificationManager + push_to_user()
- [x] `backend/app/api/v1/notifications_ws.py` — WS endpoint `/api/v1/ws/notifications/{user_id}`
- [x] Redis pub/sub fan-out: publish → subscribe → forward to WS
- [x] Frontend: `useNotifications.ts` composable
- [x] Frontend: `NotificationBell.vue` component
- [x] Integration trong `DashboardView.vue`

### 4. Shift Conflict Detection

- [x] `StaffScheduleService.check_shift_conflicts()` trong staff_service.py
- [x] Overlap detection: same day_of_week + overlapping time
- [x] Return list conflicts (warning, configurable)

### 5. KB Content Upload Helper

- [x] Tab "Tai lieu nhan vien" trong KnowledgeBaseView.vue
- [x] Quick-add presets: SOP, Policy, Onboarding, FAQ noi bo
- [x] Filter hien thi tai lieu co tags: staff, onboarding, policy, operations
- [x] Info banner huong dan admin

## Notes

- Leave request va attendance la 2 feature doc lap, co the trien khai song song
- Notification dung Redis pub/sub da co trong `backend/app/core/redis.py`
- Shift conflict detection nen la warning, khong block cung (configurable qua GlobalConfig)
- KB content upload van dung API hien co `/api/v1/kb`, chi can them UI preset tags
- Uu tien: Leave Request > Conflict Detection > Attendance > Notification > KB Helper
- [2026-03-08] Epic da hoan thanh toan bo. File model: leave_request.py, attendance_log.py. API: leave_requests.py, attendance.py, notifications_ws.py. Core: notification_ws.py. Migration: g2h3i4j5k6l7. Frontend: LeaveRequestView, LeaveRequestManagementView, AttendanceView, NotificationBell, useNotifications composable. Sidebar + Router da cap nhat. KB tab "Tai lieu nhan vien" da them.
- [2026-03-08] Redesign 20 views sang shadcn-vue: Group 1 (zero shadcn) — MultiOrgAnalyticsView, GlobalConfigSettingsView, CustomersView, CannedResponsesSettingsView, WidgetSettingsView rewritten fully. Group 2 (partial) — TaxCalendarView (Select/Textarea/Checkbox, remove scoped CSS), AttendanceView (Card/Badge), SyncDashboardView (Table/*), StaffLiveChatView (Textarea), KnowledgeBaseView (Table/* for legal tab). Group 3 (minor) — FAQSuggestionsView (Collapsible). New components installed: collapsible, switch.

# Memory Folder

## Muc dich

Thu muc `memory/` luu bo nho lam viec cho cac nhom TODO lon, de agent va dev co the:

- nam nhanh project nay dang lam gi
- biet tech stack va ngon ngu dang dung
- theo doi cac epic/TODO dang mo
- cap nhat state da xong, dang lam, blocked, next

## Cau truc

- `memory/project-context.md`: tong quan du an, domain, tech stack, entry points chinh
- `memory/todo-index.md`: chi muc tong hop tat ca epic va trang thai
- `memory/todos/`: TODO chi tiet theo tung epic (chi chua epic dang active hoac todo)
- `memory/todos/done/`: archive cac epic da hoan thanh (status: done) — chi doc, khong edit

## Cach dung

1. Doc `project-context.md` de lay context nhanh.
2. Doc `todo-index.md` de biet epic nao dang mo.
3. Mo file trong `memory/todos/` de xem TODO lon va TODO nho.
4. Khi xong 1 muc, cap nhat trang thai ngay trong file TODO tuong ung.
5. Neu scope thay doi, cap nhat lai `todo-index.md` truoc.

## Nguyen tac cap nhat state

- `todo`: chua bat dau
- `in_progress`: dang lam
- `blocked`: bi chan
- `done`: da xong
- `deferred`: de sau

## Ghi chu

Day la bo nho van hanh, khong thay the tai lieu thiet ke chi tiet trong `docs/`.

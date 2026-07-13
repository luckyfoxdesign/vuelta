# Привести Go-операции и проверки к правилам качества

**Commits:**
- app — no commit (folder-only changes, explicitly authorized)

## What Changed

- Контексты прокинуты от pipeline к внешним git и docker операциям; добавлены cancellation и timeout тесты.
- В Docker Compose добавлена race-проверка с CGO и compiler toolchain.
- Go-исходники отформатированы; `gofmt`, test, race и lint проходят.

[Full plan](../long/13-07-26-app-fix-go-quality-cancellation.md)

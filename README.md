# Proposal Builder (starter)

Учебный проект. Исходный код приложения предстоит написать. Прочитайте `AGENTS.md` и `docs/`. Все тесты MVP лежат в `tests/`. Готовые skill, reviewer и команда `/verify` лежат в скрытой папке `.opencode/`.

## Подготовка до занятия
Python 3.11+, Git, OpenCode V2 (версию фиксирует преподаватель), настроенный провайдер модели. Создайте и активируйте `.venv` в каталоге проекта; установите зависимости:

```bash
python -m venv .venv
# POSIX: source .venv/bin/activate
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
Если на Windows `python` недоступен, используйте `py -3.11` для создания venv; при ограничениях PowerShell используйте `\.venv` через её python.exe или терминал cmd. Не ослабляйте системные политики безопасности.

После реализации из корня проекта в активированном окружении:

```bash
python -m app.main
python -m pytest -q
```
Запуск и тесты выполняются в разных терминалах (или остановите сервер перед тестами). Открыть `http://127.0.0.1:5000`. Остановить сервер: Ctrl+C. Агент обновляет этот README по результатам реализации.

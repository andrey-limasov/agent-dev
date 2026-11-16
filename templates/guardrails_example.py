"""Новые проверки итога кодом: linter_result против настоящего ruff и правило not_found.

Каркас практики 6. Копируется в репозиторий помощника:

    cp <клон курса>/templates/guardrails_example.py ai/guardrails.py

и подключается в слоте «TODO по вашему контракту» функции check_result в ai/crew_result.py —
двумя добавленными строками, без удаления и замены строк каркаса практики 5:

    from ai.guardrails import linter_problems          # в импорты, перед ai.tools.generated_files
    problems.extend(linter_problems(result, root))      # в слот, после строки TODO

Нарушение попадает в список check_result, и run_and_check печатает его как обычно:
«Отказ кода: linter_result «замечаний нет», а ruff нашёл I001 в generated/test_version.py.»,
код возврата 1, файл в generated/ остаётся человеку. Вызовов модели проверка не добавляет.

Обязательно (решение курса): код сам запускает линтер на test_file, и два теста курса в
tests/test_team_contract.py зелёные: ruff чист — код 0; ruff нашёл замечания, а поле говорит,
что их нет, — «Отказ кода». Что ещё считать расхождением — правило вашей команды из
docs/reliability.md, раздел 1, строка «Проверка linter_result кодом»: его задаёт SAYS_CLEAN.

Линтер запускается как run_linter для generated/: --isolated, правила ruff по умолчанию,
без конфигурации бэкенда. Файла нет — проверка молчит: об этом уже сказала проверка
_file_problems практики 5. ruff не запустился — отдельное нарушение: поле не проверено.

По выбору команды:
- not_found_problems — правило П (search_status не found, а test_cases не пуст), если в
  разделе 1 у строки П записано «отказ кода»: ещё строка в слоте и тест в
  tests/test_team_contract.py.
- Guardrail задачи Task(guardrail=…) — справка «Guardrail задачи в CrewAI» в
  workshops/materials-6.md: функция получает output, у которого на первой попытке
  output.pydantic равен None, поэтому разбирает output.raw сама и при успехе возвращает
  (True, output.raw); отказ — повтор задачи той же моделью, попытки кончились — «Сбой
  запуска», а не «Отказ кода». Курс его не требует.

CrewAI здесь не импортируется: модуль загружают обязательные тесты tests/.
"""

import json
import subprocess
from pathlib import Path

# Что считается «поле говорит, что замечаний нет»: сравнивается текст поля без пробелов по
# краям, в нижнем регистре и без точки в конце.
# TODO по вашему правилу (docs/reliability.md, раздел 1).
SAYS_CLEAN = ("", "0", "нет", "замечаний нет", "нет замечаний", "ошибок нет", "all checks passed!")
RUFF_TIMEOUT_S = 30


def ruff_rules(target: Path) -> list[str] | None:
    """Коды правил ruff на файле, как у run_linter для generated/; None — ruff не запустился."""
    try:
        # find_ruff_bin(), а не «python -m ruff»: на Windows обёртка не прерывается по таймауту
        from ruff import find_ruff_bin

        cmd = [find_ruff_bin(), "check", "--isolated", "--no-cache", "--no-fix", "--output-format=json", "--", str(target)]
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=RUFF_TIMEOUT_S, check=False)
    except (ImportError, OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode not in (0, 1):  # 0 — замечаний нет, 1 — есть; иначе ruff упал
        return None
    try:
        findings = json.loads(done.stdout)
    except ValueError:
        return None
    return sorted({item["code"] for item in findings if item.get("code")})


def linter_problems(result, root: Path) -> list[str]:
    """linter_result против повторного запуска ruff на test_file -> список нарушений для check_result."""
    if not result.test_file:
        return []
    target = Path(root) / result.test_file
    if not target.is_file():
        return []
    rules = ruff_rules(target)
    if rules is None:
        return ["linter_result не проверен: ruff не запустился"]
    if rules and result.linter_result.strip().lower().rstrip(".") in SAYS_CLEAN:
        return [f"linter_result «{result.linter_result}», а ruff нашёл {', '.join(rules)} в {result.test_file}"]
    return []


def not_found_problems(result) -> list[str]:
    """Правило П, по выбору команды: статус не found, а test_cases не пуст."""
    if result.search_status != "found" and result.test_cases:
        return [f"search_status {result.search_status}, а test_cases не пуст"]
    return []

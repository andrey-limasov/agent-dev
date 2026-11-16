# Практика 6. Retry, fallback и тесты Crew на моках: зелёный пайплайн помощника

**Длительность:** 180 минут (2 пары)
**Формат:** самостоятельная командная работа по этому руководству. Pair Programming со сменой ролей Driver / Navigator, в блоке 2 — две пары параллельно, тесты до кода, в конце — peer review с соседней командой и ADR.
**Роль преподавателя:** организационная. Он следит за временем, объявляет стоп-точки, фиксирует прогресс команд и назначает пары для peer review. Всё содержание занятия — в этом файле и по ссылкам из него.

> Руководство рассчитано на то, что вы дойдёте до конца сами. Если шаг не получается — сначала читайте блок «Если не получилось» у этого шага, потом таблицу Troubleshooting в конце файла, потом документацию по ссылке.

**Проверено на:** `crewai==1.15.22`, `pytest==9.1.1`, `pytest-cov==7.1.0` (с ним приходит `coverage 7.17.3`), `ruff==0.17.0`, ноябрь 2026. Решения каркасов этого занятия проверены запуском на копиях репозитория помощника после практики 5 — со своим бэкендом и с «Заметками», без модели и без сети: сервер Linux, Python 3.12; ноутбук Windows 11, Python 3.13 и 3.11, Git Bash и PowerShell 5.1 (только pytest и ruff). Инструкция пройдена целиком двумя прогонами: свой бэкенд, одна машина, Git Bash; «Заметки», маршрут «влить нельзя», две машины, вторая — Windows 11 с PowerShell 5.1 (git, pytest, ruff, копирование файлов). Проверка `linter_result` в `check_result`: 42 обязательных теста практики 5 зелёные на обоих репозиториях, в diff `ai/crew_result.py` только добавленные строки. Тексты тестов этого файла с каркасами [`templates/pytest_llm_mock.py`](../templates/pytest_llm_mock.py), [`templates/guardrails_example.py`](../templates/guardrails_example.py), [`templates/retry_patterns.py`](../templates/retry_patterns.py): после сведения `tests/` — `125 passed`, `tests_crew/` — `11 passed`, попыток подключения к сети — 0; `ruff check --extend-exclude generated .` по ним чист. Время на Windows (Python 3.13): `tests/` — 26 с по счёту pytest, около 40 с вместе с запуском Python; `tests_crew/` — 9–13 с по счёту pytest, 35–50 с вместе с загрузкой CrewAI; на нагруженном ноутбуке в прогоне инструкции — `tests/` 45–88 с, `tests_crew/` 112–163 с (до 98 с по счёту pytest), первый запуск после свежей установки зависимостей — 201 с. Повторы: HTTP-заглушка вместо модели, настоящие `get_llm()` и `crewai.LLM` с `max_retries=2` и `timeout=` — по 9 запросов на 503, 429, обрыв и таймаут; граница «3 × `timeout` = лимит задачи» проверена в масштабе 1:30, на 900 с в натуре не запускалась. Сбои без модели через `python -m ai generate-tests` (Ollama на порту 1, пустой ключ облака) — на сервере Linux: код 1, без `Traceback`. Покрытие двумя шагами: 68 % после `tests/`, 78 % после тестов Crew. Workflow — на GitHub Actions во временном приватном репозитории (PR в `main`, Python 3.12): job `lint` — 49 с, job `test` — 1 мин 6 с, из них установка без кэша `pip` — 44 с; job идут параллельно, весь запуск — 1 мин 10 с; `125 passed`, `11 passed, 209 warnings`, `TOTAL` 68 % и 78 %. Запуск Crew с моделью из домашнего задания (сервер Linux, GPU, `qwen3:4b-instruct`, 8 запусков, 9–11 вызовов LLM, около минуты на запуск): при проверке каркасов свой бэкенд — один раз код 0, один раз `Отказ кода: linter_result «замечаний нет», а ruff нашёл I001 …`, «Заметки» — оба раза `Отказ кода` с той же причиной; в прогонах инструкции свой бэкенд — оба раза `Отказ кода` с той же причиной (11 вызовов), «Заметки» — оба раза код 0: в поле «замечаний осталось», ruff нашёл `I001` (10 вызовов). Не проверялись: время job с кэшем `pip`, команды CLI на Windows (шаг 2.7 и домашнее задание в PowerShell), macOS, запуски Crew на Python 3.11 и 3.13, вариант «правило П уже в слоте с практики 5» в шагах 2.3 и 2.5 (его числа — расчётные).

---

## Что вы сделаете сегодня

**Проблема.** На воркшопе 6 вы записали в `docs/reliability.md`, кто ловит каждую ошибку итога, какие тесты Crew нужны и что делать при каждом сбое модели. Пока это таблица: ни один тест не запускает настоящую Crew, поле `linter_result` проверяет только человек, при неработающей Ollama человек получает длинный вывод CrewAI, а при пустом ключе облака — traceback. CI у помощника нет. Сегодня таблица становится кодом и зелёным пайплайном: тесты Crew на фальшивой LLM, проверка `linter_result` кодом, повторы и понятное сообщение при сбое, job CI на каждый Pull Request. Модель на занятии не вызывается.

В конце занятия в репозитории помощника `<проект>-assistant` будет:

1. Ветка `feature/reliability` и Pull Request в `main` с комментариями соседней команды.
2. `tests_crew/` — тесты Crew на фальшивой LLM по разделу 2 вашего `docs/reliability.md`: Crew и Tools настоящие, модель подменена. Своя команда `python -m pytest tests_crew -q`; `tests/` и тест `test_tests_do_not_import_crewai` не меняются.
3. `ai/guardrails.py` и две добавленные строки в `ai/crew_result.py` — импорт и вызов в слоте TODO `check_result`: код сам запускает `ruff` на файле теста и сверяет с полем `linter_result`. Обязательные тесты курса — в `tests/test_team_contract.py`, коммит с ними раньше кода.
4. Повторы и запасной путь: `max_retries` и `timeout` в `get_llm()` из настроек; `ai/llm_errors.py` — совет человеку после строки `Сбой запуска: …`; пустой ключ облака — одна строка вместо traceback. Два сбоя без модели (Ollama не отвечает, пустой ключ) — выводы в описании PR.
5. `.github/workflows/ci-assistant.yml` — job `lint` и job `test` с двумя шагами: `tests/` и тесты Crew. Зелёная отметка у PR, время шагов и строка покрытия `TOTAL`.
6. В `docs/reliability.md`, раздел 4, строка 7 — какой тест лучший и есть ли у него дубль в бэкенде; Draft Pull Request этого теста в бэкенд или причина, почему его нет.
7. `docs/adr/006-reliability-and-mocks.md` — ADR 006 помощника «Принято» с результатом job CI; `docs/reliability.md` по факту.

**Помощник только читает бэкенд.** Тест в бэкенд переносит и предлагает человек, обычным Pull Request по правилам бэкенда.

---

## Таймлайн

| Время | Блок | Что должно быть готово к концу блока |
|---|---|---|
| 00:00–00:05 | Блок 0. Exit ticket воркшопа 6 | Преподаватель зачитал 2–3 стикера; строка «Наши моки не поймают» на черновике |
| 00:05–00:25 | Блок 1. Роли, ветка, старт | Роли и две пары; `feature/reliability` с `docs/reliability.md` и ADR 006; `pytest-cov` в `requirements.txt`; `python -m pytest -q` зелёный |
| 00:25–01:20 | Блок 2. Две пары одновременно | Пара 1: тесты Crew, строка `linter_result` красная. Пара 2: проверка `linter_result`, повторы и советы, два сбоя без модели |
| 01:20–01:30 | Сведение кода двух пар | На одной машине обе команды pytest без `failed` |
| 01:30–02:05 | Блок 3. CI помощника | Workflow в ветке, PR открыт, job зелёный или причина красного записана |
| 02:05–02:20 | Блок 4. Лучший тест в бэкенд | Строка 7 раздела 4; Draft PR в бэкенд или причина |
| 02:20–02:55 | Блок 5. PR, peer review, ADR | Описание PR, review в обе стороны, ADR 006 «Принято» |
| 02:55–03:00 | Итог | Ответ по чек-листу самопроверки |

Перерыв — в шаге 3.2, после запуска первого job CI. Одна машина или одна пара — маршрут в начале блока 2.

**Сколько это идёт.** Тесты Crew загружают CrewAI. На Windows один запуск `python -m pytest tests_crew -q` — 35–90 секунд вместе с загрузкой CrewAI, первый за сессию — около полутора минут, на нагруженном ноутбуке (антивирус, другие программы) — до трёх минут, первый после установки зависимостей — до 3–4 минут; пока не вернулось приглашение командной строки, тесты идут, Ctrl+C не нажимайте. Время, которое печатает сам pytest, меньше: в него не входит загрузка. На Linux — около 6 секунд. `tests/` после проверки `linter_result` на Windows идёт на 7–9 секунд дольше: каждый тест с файлом запускает `ruff`. Шаги 2.1–2.3 рассчитаны на 5–6 запусков тестов Crew. Модель не вызывается ни в одном шаге занятия.

---

## Подготовка ДО занятия

Не больше 20 минут. Пункты 1–3 делает один участник, пункт 4 — каждый.

### 1. Хвосты воркшопа 6 и строка в чат (один участник, 5 мин)

[Домашнее задание воркшопа 6](workshop-6.md#домашнее-задание-к-практике-6), пункты 1 и 5: PR практики 5 `feature/api-contract` → `main` помощника влит, в ветке `feature/reliability` лежат `docs/reliability.md` и `docs/adr/006-reliability-and-mocks.md` со статусом «Предложено». Не влит, файлы не закоммичены или ветки нет — шаг 1.2.

До занятия пришлите в чат курса одну строку:

```
Команда N: PR практики 5 — влит / не влит, можно влить / не влит, влить нельзя / нет; feature/reliability — есть / файлы у <имя>; бэкенд — свой / «Заметки»; практика 6 «Конфигурирования» — прошла / ещё нет / не применяется («Заметки»)
```

От неё зависят шаг 1.2 и блок 4.

### 2. Клон курса (один участник, 2 мин)

```bash
git -C <клон курса> pull
ls <клон курса>/templates/pytest_llm_mock.py <клон курса>/templates/ci-assistant.yml
```

PowerShell: `git -C <клон курса> pull`, затем `Test-Path <клон курса>\templates\pytest_llm_mock.py, <клон курса>\templates\ci-assistant.yml`.

**Как понять, что получилось.** `ls` печатает оба пути (PowerShell — `True` дважды). В `templates/` появились каркасы цикла 6: `pytest_llm_mock.py`, `guardrails_example.py`, `retry_patterns.py`, `ci-assistant.yml`, `test-coverage-report.md`.

**Если не получилось.** `pull` не проходит — архив репозитория курса (Code → Download ZIP на [странице репозитория](https://github.com/andrey-limasov/agent-dev)).

### 3. GitHub Actions в репозитории помощника (один участник, 3 мин)

На странице репозитория помощника: Settings → Actions → General, раздел «Actions permissions» — Actions не выключены. Где это и какие бывают значения — [GitHub Docs: Managing GitHub Actions settings for a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository), раздел *Managing GitHub Actions permissions for your repository* (3 мин).

**Как понять, что получилось.** Выбран вариант, разрешающий запуск workflow (обычно — разрешены все actions). У репозитория есть вкладка Actions. Если на ней кнопка «Enable Actions on this repository» — нажмите её: в новом репозитории Actions бывают выключены, даже если в Settings разрешены все actions.

**Если не получилось.** Нет прав на Settings — попросите владельца репозитория. Репозиторий не на GitHub — шаблон workflow сегодня не подойдёт: «Если не получилось» шага 3.1.

### 4. Перечитать (каждый, ≈ 10 мин)

| Что | К какому шагу | Время |
|---|---|---|
| Свой `docs/reliability.md`, разделы 2 и 3 — сегодня это техническое задание; раздел 1, строка «Проверка `linter_result` кодом» | 2.1–2.7 | 5 мин |
| Шаги своей пары в блоке 2 этого файла: 2.1–2.3 для пары 1, 2.4–2.7 для пары 2 (пары договорите в чате команды) | 2.1–2.7 | 5 мин |

Ollama на занятии не нужна. Стенд или файл схемы нужен паре 2 для шага 2.7 — как в [шаге 1.3 практики 5](practice-5.md#шаг-13-стенд-и-адрес-на-машине-crew-10-мин).

---

## Блок 0. Exit ticket воркшопа 6 (00:00–00:05)

Преподаватель зачитывает 2–3 ответа со стикеров на вопрос «Какой ответ модели ваши тесты на моках не поймают никогда и кто его поймает?». Driver в это время открывает терминал в корне помощника и активирует окружение. Navigator до зачитывания записывает на черновике строку `Наши моки не поймают: <ответ>; поймает: <кто>` — то, что команда написала на стикере. Строка пойдёт в ADR 006, раздел «Последствия» (шаг 5.3). Не помните — договоритесь сейчас.

> **Стоп-точка (00:05)** — преподаватель: зачитайте 2–3 ответа со стикеров и объявите начало блока 1.

---

## Блок 1. Роли, ветка, старт (00:05–00:25)

### Шаг 1.1: Роли и две пары (2 мин)

**Driver** — клавиатура, проговаривает вслух, что делает. **Navigator** — держит открытыми `docs/reliability.md` и этот файл, сверяет код с разделами 2 и 3.

В блоке 2 команда работает **двумя парами** параллельно, каждая на своей машине:

- **Пара 1** — тесты Crew на фальшивой LLM (шаги 2.1–2.3). Ей не нужны ни стенд, ни Ollama.
- **Пара 2** — проверка `linter_result`, повторы и советы при сбое (шаги 2.4–2.7). Для шага 2.7 ей нужен стенд бэкенда или файл схемы.

Команда из трёх человек: третий участник начинает пару 2 один (шаги 2.4–2.5). С шага 2.6 к нему переходит Navigator пары 1; оставшийся участник пары 1 доводит шаги 2.2–2.3 один. Кто с кем работал, запишите в описании PR. Одна машина или одна пара — маршрут в начале блока 2. Назовите **машину сведения** — машину пары 2: на ней в 01:20 сойдётся весь код. Роли меняются на стоп-точках 00:50, 01:30 и 02:20.

**Как понять, что получилось.** Каждый называет свою роль и пару; названа машина сведения.

### Шаг 1.2: Ветка `feature/reliability` (10 мин)

**Зачем это нужно.** Занятие начинается с ветки, где есть код практики 5 и техническое задание воркшопа 6. Состояние PR практики 5 у команд разное.

**Что сделать.** Из корня помощника (одинаково в Git Bash и PowerShell). `ls-tree` проверяет, влит ли PR практики 5 в `main`, `branch` — есть ли уже ветка:

```
git fetch
git ls-tree --name-only origin/main ai/crew_result.py ai/__main__.py
git branch -a --list "*reliability*"
```

Найдите свой случай и сделайте только его. Признаки проверяет и маршрут выбирает один участник — тот, у кого незакоммиченные `docs/reliability.md` и ADR 006, если они есть. Остальные выполняют только то, что в строке этого маршрута сказано про остальных, после его `git push`: проверь они признаки сами, попали бы в другую строку.

| Маршрут | Признак | Что сделать |
|---|---|---|
| **(а) PR влит, ветка есть** | `ls-tree` напечатал обе строки, ветка найдена | Один участник: `git switch feature/reliability`, `git pull`, `git merge --no-edit origin/main`, `git push`. Остальные после него: `git switch feature/reliability`, `git pull` |
| **(а′) PR влит, ветки нет, файлы в рабочей папке** | `ls-tree` напечатал обе строки, ветки нет | Тот, у кого файлы: [домашнее задание воркшопа 6](workshop-6.md#домашнее-задание-к-практике-6), пункт 5, начиная с `git switch main` |
| **(б) «Влить нельзя»** | `ls-tree` ничего не напечатал, ветки нет; в описании PR практики 5 — что мешает; `docs/reliability.md` и ADR 006 незакоммичены у одного участника | Тот, у кого файлы, — команды ниже. Остальные после его `git push`: `git fetch`, `git switch feature/reliability` |
| **(б′) PR не влит, влить нельзя, ветка есть** | `ls-tree` ничего не напечатал, ветка найдена; в описании PR практики 5 — что мешает (причин против нет — маршрут (в)) | Один участник: `git switch feature/reliability`, `git pull`, `git merge --no-edit origin/feature/api-contract`, `git push`. Остальные после него: `git fetch`, `git switch feature/reliability`, `git pull`. Первая строка описания PR — как в (б), абзац ниже |
| **(в) PR не влит, влить можно** | `ls-tree` ничего не напечатал (ветка есть или нет); PR открыт, причин против нет | Влейте PR сейчас в веб-интерфейсе (одобряет участник, который не автор PR), 2 минуты. Затем `git fetch` и снова команды выше — это маршрут (а) или (а′). Команды и действия «один участник» в нём выполняет тот же участник, что проверял признаки, а не автор слияния |
| **(г) PR не было** | В чате курса нет ссылки на PR практики 5; `origin/feature/api-contract` есть | Откройте PR `feature/api-contract` → `main` сейчас (2 минуты) и вернитесь к развилке: можно влить — (в), нельзя — (б) или (б′) |
| **(д) Воркшоп 6 пропущен** | `docs/reliability.md` нет ни у кого | Ветка — по своему случаю выше, без `git add` файлов, которых нет. Затем «Если не получилось», последний пункт |

Маршрут (б), у участника с незакоммиченными файлами:

```
git switch main
git pull
git switch -c feature/reliability
git merge --no-edit origin/feature/api-contract
git add docs/reliability.md docs/adr/006-reliability-and-mocks.md
git commit -m "docs: add reliability design and ADR 006 draft"
git push -u origin feature/reliability
```

Незакоммиченные файлы при смене ветки остаются в рабочей папке. В первой строке описания PR этого занятия напишите, что в него вошёл код практики 5, а возможно, и практик 3–4 (если их PR тоже не влиты); после слияния PR практики 5 эта разница уйдёт сама.

**Как понять, что получилось.** Команда

```
git ls-files docs/reliability.md docs/adr/006-reliability-and-mocks.md ai/crew_result.py
```

печатает все три строки, а `git status --short` не показывает `docs/`.

**Если не получилось**

- `error: Your local changes to the following files would be overwritten` — на этой машине незакоммиченные правки. Закоммитьте их или отложите: `git stash`, команда, `git stash pop`.
- `error: The following untracked working tree files would be overwritten by checkout` — у вас своя копия файла, а в ветке закоммиченная. Отложите файл: `mv docs/reliability.md ../reliability-mine.md` (PowerShell: `Move-Item docs/reliability.md ../reliability-mine.md`), повторите `git switch` и перенесите свои правки вручную.
- `CONFLICT` при `git merge` — откройте файл, оставьте строки обеих версий, удалите маркеры `<<<<<<<`, `=======`, `>>>>>>>`, затем `git add <файл>` и `git commit --no-edit`.
- `fatal: invalid reference: feature/reliability` — ветка ещё не опубликована. Дождитесь `git push` участника с файлами, затем `git fetch` и `git switch feature/reliability`.
- `fatal: pathspec '...' did not match any files` — файл у другого участника. Он выполняет эти команды у себя, вы — команды остальных участников.
- Маршрут (д), воркшоп пропущен: скопируйте [каркас `docs/reliability.md`](materials-6.md#каркас-docsreliabilitymd) в `docs/reliability.md` и за 10 минут заполните минимум — в разделе 2 строки «тест найден и записан», «Кодер не записал файл», «сбой модели» и «`linter_result` лжёт» (образцы — шаги 2.1–2.3), в разделе 3 строки Л1–Л3, под таблицей раздела 1 — строки «Проверка `linter_result` кодом: …» и «Правило `not_found`: …» (на них опираются шаги 2.3 и 2.5), раздел 4 — каркасом как есть, строки 7–8 заполните в шаге 4.1. ADR 006 создайте по [каркасу](materials-6.md#каркас-adr-006-помощника) и заполните только «Контекст». Закоммитьте оба файла: `git add docs/reliability.md docs/adr/006-reliability-and-mocks.md`, `git commit -m "docs: add reliability design and ADR 006 draft"`, `git push`. Остальные строки — дома; запишите это в первой строке описания PR.

### Шаг 1.3: Клон курса, `pytest-cov`, проверка старта (8 мин)

**Зачем это нужно.** Отчёт о покрытии в CI считает `pytest-cov`; в `requirements.txt` помощника его пока нет, а CI ставит только этот файл. Перед блоком 2 у обеих пар должен быть зелёный старт: иначе непонятно, что сломали сегодня.

**Что сделать.** Один участник (Driver), из корня помощника.

1. Обновите клон курса, если ещё не обновили: `git -C <клон курса> pull`.
2. Допишите в конец `requirements.txt` строку, остальные строки не меняйте (`crewai==1.15.22` и `ruff==0.17.0` закреплены):

```
pytest-cov==7.1.0
```

3. Допишите в конец `.gitignore` строку — файл данных покрытия не коммитится:

```
.coverage
```

4. Установите и проверьте старт (одинаково в Git Bash и PowerShell):

```bash
python -m pip install -r requirements.txt
python -m pytest -q
ruff check --extend-exclude generated .
```

5. Закоммитьте и отправьте:

```bash
git add requirements.txt .gitignore
git commit -m "chore: add pytest-cov for coverage report"
git push
```

Остальные участники: `git pull`, затем `python -m pip install -r requirements.txt` на своей машине.

**Как понять, что получилось.** `pip` заканчивается строкой `Successfully installed coverage-7.17.3 pytest-cov-7.1.0` (версия `coverage` может быть новее); на Windows эта установка идёт до трёх минут. `python -m pytest -q` — `N passed` без `failed` (после практики 5 на проверочных репозиториях — 116 и 115). Вывод `ruff check` запишите на черновик как есть, править его будете в шаге 3.1: на коде практик 1–5 он бывает и `All checks passed!`, и, например, ``BLE001 Do not catch blind exception: `Exception` `` со строкой `--> ai/tools/list_endpoints.py:78:12` под ней (на Windows — `ai\tools\list_endpoints.py`), фрагментом кода и итогом `Found 1 error.`

`--extend-exclude`, а не `--exclude`: `--exclude` заменяет список каталогов, которые ruff пропускает по умолчанию, и тогда проверяются `.venv/` и `node_modules/`.

**Если не получилось**

- `ERROR: Could not find a version that satisfies the requirement pytest-cov==7.1.0` — сеть не пускает к PyPI или опечатка в строке. Проверьте строку; сети нет — мобильный интернет на 1 минуту.
- `python -m pytest -q` красный до любых правок — старт сломан вне этого занятия: `git log --oneline -5` и `git status --short`; не тратьте на это больше 5 минут, запишите в лист преподавателя и в первую строку описания PR, работайте дальше.
- `ruff: command not found` — окружение не активировано: в выводе `pip` не та папка venv.

> **Стоп-точка (00:25)** — преподаватель: объявите деление на две пары и начало блока 2. Отметьте команды, у которых `git ls-files docs/reliability.md docs/adr/006-reliability-and-mocks.md ai/crew_result.py` печатает меньше 3 строк, и маршрут шага 1.2.

---

## Блок 2. Две пары одновременно (00:25–01:20)

Пара 1 выполняет шаги 2.1–2.3, пара 2 — шаги 2.4–2.7, одновременно, каждая на своей машине. Обе пары пушат в `feature/reliability`: `rejected` при `git push` — `git pull --rebase`, затем `git push`. Правки не оставляйте незакоммиченными.

**Одна машина или одна пара в команде.** На занятии: шаги 2.4–2.6 (без файла `tests_crew/test_llm_failures.py`), затем 2.1, затем в шаге 2.2 тесты сценариев «Кодер не записал файл» и «сбой модели». Проверку `linter_result` уже показал переход 2.4 → 2.5: тест красный до кода, зелёный после. Дома, в тот же PR: шаг 2.3 (строка «`linter_result` лжёт» и строка П), `tests_crew/test_llm_failures.py` из шага 2.6 отдельным коммитом `test:`, остальные тесты шага 2.2 и шаг 2.7 — командами и сообщениями коммитов этих шагов; контрольные вопросы после шага 2.3 (раздел «Сведение кода двух пар», «Контрольные вопросы»); вслед за ними — правки шага 5.3 для этих тестов: в разделе 2 снять пометки и вписать имена тестов в «Что проверяет тест», в ADR 006 — строка «Сбои без модели». Эти правки — отдельный коммит после коммитов `test:`, командами шага 5.3 с тем же сообщением `docs: accept ADR 006 with CI result`. Запишите это в описании PR. Сведение кода не нужно: его 10 минут уходят на эти шаги. Ожидаемые числа у одной машины другие: в шаге 2.1 `python -m pytest -q` даёт число после шага 2.6, а не шага 1.3; в шаге 2.2 на занятии — `3 passed` (строки 1, 2 и 6). К 01:30 — обе команды pytest без `failed`, затем блок 3, как у всех.

### Шаг 2.1 (пара 1): Каркас `tests_crew/` и первый тест (15 мин)

**Зачем это нужно.** Обязательные тесты практики 5 подменяют `kickoff` целиком: сборку Crew, подключение Tools и то, что каждый агент берёт модель из `get_llm()`, не проверяет ни один тест. Тест Crew запускает настоящую Crew помощника: подменены только модель, схема и корни. Каркас — правило курса из шапки раздела 2 вашего `docs/reliability.md`, вы пишете строки таблицы.

**Что сделать**

1. Скопируйте каркас — он становится `tests_crew/conftest.py`:

```bash
mkdir -p tests_crew
cp <клон курса>/templates/pytest_llm_mock.py tests_crew/conftest.py
```

   PowerShell: `New-Item -ItemType Directory -Force tests_crew`, затем `Copy-Item <клон курса>\templates\pytest_llm_mock.py tests_crew\conftest.py`.

2. Прочитайте в паре docstring `tests_crew/conftest.py` (3 мин). Navigator сверяет со справкой [«Моки в курсе»](materials-6.md#справка-моки-в-курсе): что подменяется и где, три обязательных места фальшивой LLM. Что здесь важно для чтения падений:
   - Фикстура `fake_llms(ответы Исследователя, ответы Кодера)` подменяет `ai.run_crew.get_llm` и возвращает две фальшивые LLM. Каждый вызов модели отдаёт следующий ответ из списка: вызов Tool, итог задачи (строка) или исключение. После теста `llm.calls` — что CrewAI передал в каждый вызов, `llm.answers` — что осталось в очереди.
   - Фикстура `workspace` создаёт временные бэкенд и корень помощника и возвращает корень: файл теста Кодер пишет в его `generated/`, а не в ваш.
   - `no_network` работает в каждом тесте сама: любая попытка подключения к сети роняет тест. Так тест заметит, что агент взял модель мимо `get_llm()`.
   - Бэкенд в тесте — не ваш, а маленький `main.py` с `GET /version` из каркаса (`DEFAULT_BACKEND_FILES`): тест проверяет код помощника, а не бэкенд.

3. Создайте `tests_crew/test_reliability.py` — начало файла и тест строки «тест найден и записан» (в каркасе раздела 2 это строка 1). Номер в имени теста — номер строки вашего раздела 2:

```python
"""Тесты Crew на фальшивой LLM: строки раздела 2 docs/reliability.md.

Crew и Tools настоящие. Модель, схему и корни подменяют фикстуры tests_crew/conftest.py,
бэкенд — DEFAULT_BACKEND_FILES оттуда же (GET /version). Номер в имени теста — номер
строки раздела 2.
"""

import json

from ai import run_crew

TASK = ["python -m ai generate-tests", "Нужен тест: GET /version отвечает 200, в ответе version"]
TEST_FILE = "generated/test_version.py"
TEST_CODE = (
    "from fastapi.testclient import TestClient\n"
    "from main import app\n\n\n"
    "def test_version():\n"
    '    response = TestClient(app).get("/version")\n'
    "    assert response.status_code == 200\n"
    '    assert response.json()["version"] == "1.0.0"\n'
)
RESEARCH_NOTE = (
    "эндпоинт: GET /version; файл: main.py, функция version, строка 7; статус: 200; "
    'тело: version: "1.0.0" (main.py:3, APP_VERSION); импорт: from main import app; '
    "статус поиска: найдено"
)
READ_MARK = "APP_VERSION"  # строка из main.py бэкенда теста: её вернёт настоящий read_file


def tool_call(name: str, **arguments) -> list[dict]:
    """Ответ фальшивой LLM «вызови Tool» в формате OpenAI: Tool выполнит настоящий CrewAI."""
    return [{"id": f"call_{name}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)}}]


def result(**changes) -> str:
    """Итог Кодера — JSON по CrewResult; changes заменяют поля."""
    data = {
        "search_status": "found",
        "test_file": TEST_FILE,
        "test_cases": [{
            "name": "test_version", "method": "GET", "path": "/version", "expected_status": 200,
            "expected_fields": [{"field": "version", "value": "1.0.0"}], "source": "main.py:3",
        }],
        "linter_result": "замечаний нет",
        "note": "тест проверяет GET /version",
    }
    return json.dumps(data | changes, ensure_ascii=False)


RESEARCHER_FOUND = [tool_call("get_openapi_schema"), tool_call("read_file", path="main.py"), RESEARCH_NOTE]
RESEARCHER_NOT_FOUND = [tool_call("get_openapi_schema"), "статус поиска: не найдено (GET /version)"]
NOT_FOUND = result(search_status="not_found", test_file="", test_cases=[], note="эндпоинта нет в схеме")


def coder_found(code: str = TEST_CODE) -> list:
    return [tool_call("write_generated", path=TEST_FILE, content=code), tool_call("run_linter", path=TEST_FILE), result()]


def printed(capsys) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_row1_found(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_FOUND, coder_found())
    assert run_crew.main(TASK) == 0
    assert '"search_status": "found"' in capsys.readouterr().out
    assert (workspace / TEST_FILE).read_text(encoding="utf-8") == TEST_CODE
    assert researcher.answers == [] and coder.answers == []  # обе очереди израсходованы
    assert READ_MARK in str(researcher.calls)  # ответ настоящего read_file
    assert "total_findings" in str(coder.calls)  # ответ настоящего run_linter
```

   Navigator сверяет с вашей строкой раздела 2: ответы Исследователя и Кодера — те же по порядку, «Что проверяет тест» — каждая проверка есть в `assert`. Ваша строка проверяет больше — допишите `assert`. На «Заметках» строка 1 написана для `POST /notes`, а тест остаётся на `GET /version` бэкенда теста: он проверяет код помощника, не бэкенд; сверяйте ответы и проверки, а не эндпоинт. Свой `POST /notes` — «Закончили раньше?», пункт «Заметки». Вызов Tool записан вызовом функции, а не текстом ReAct: настоящая `crewai.LLM` версии курса для `ollama/` и `openai/` идёт именно так.

4. Запустите обе команды (одинаково в Git Bash и PowerShell) и закоммитьте:

```bash
python -m pytest tests_crew -q
python -m pytest -q
git add tests_crew/
git commit -m "test: add crew tests on fake LLM"
git push
```

**Как понять, что получилось.** Первая команда заканчивается строками `попыток сетевого подключения: 0 []` и `1 passed, N warnings in …s`. `N warnings` — предупреждения `DeprecationWarning` из CrewAI, это норма. Вторая — то же число тестов, что в шаге 1.3 (маршрут одной машины — что после шага 2.6), без `failed`: `tests/` тесты Crew не видит.

**Если не получилось**

- `ModuleNotFoundError: No module named 'ai'` — запущен `pytest`, а не `python -m pytest`, или не из корня помощника.
- `Отказ кода: <ваша проверка практики 5>` в тесте строки 1 — ваша проверка в слоте `check_result` или своё поле `CrewResult` практики 5 сверяет итог с тем, чего нет во временном бэкенде теста. Допишите своё поле в `result()` или нужный файл в `BACKEND_FILES` файла теста («Закончили раньше?», пункт «Заметки», — как задать свои константы). Проверку не отключайте.
- `fixture 'workspace' not found` — каркас лежит не в `tests_crew/conftest.py` или под другим именем.
- `IndexError: pop from empty list` — агентов в `build_crew()` больше двух (Ревьюер практики 4): передайте в `fake_llms` третий список ответов.
- `AssertionError: FakeLLM fake-1: ответы закончились на вызове 4` в выводе или код 1 вместо 0 — модели понадобилось больше ответов, чем в списке: обычно Tool вернул ошибку, и агент спросил ещё раз. Посмотрите ответ Tool: `print(coder.calls[-1]["messages"][-1])` в тесте.
- `тест пытался выйти в сеть: [('127.0.0.1', 11434)]` — агент взял настоящую модель мимо `get_llm()`: в `build_crew()` есть `LLM(…)` или `llm=` не из `get_llm()`. Верните `llm=get_llm()` у каждого агента.
- `test_tests_do_not_import_crewai` упал во второй команде — тест Crew оказался в `tests/` или запущен одной командой `python -m pytest tests tests_crew`. Тесты Crew — только в `tests_crew/`, команды — две.

### Шаг 2.2 (пара 1): Строки раздела 2 — отказы, `not_found`, сбой модели (25 мин)

**Зачем это нужно.** Каждая строка раздела 2 — один тест. Отказ кода тест проверяет текстом строки: код 1 дают и «ответы закончились», и любой сбой. Сбой модели — числом вызовов фальшивой LLM: агент CrewAI повторяет задачу ещё дважды, и только это число покажет, что повторы на месте.

**Что сделать.** Допишите в `tests_crew/test_reliability.py` тесты своих строк. Ниже — тексты для типовых строк каркаса воркшопа: сопоставьте со своим разделом 2, номер в имени поставьте свой. Строки, которой у вас нет, не добавляйте — кроме исходов: в `tests_crew/` нужны все четыре (код 0, Отказ формата, Отказ кода, Сбой запуска), и строки «итог не JSON» нет в вашем разделе 2 — добавьте тест сейчас, а строку раздела 2 — в шаге 5.3, вместе с остальными правками «по факту». Строку, которой здесь нет, напишите по образцу (таблица под кодом).

```python
def test_row2_coder_skipped_write(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_FOUND, [result()])
    assert run_crew.main(TASK) == 1
    assert f"Отказ кода: файла {TEST_FILE} нет на диске." in printed(capsys)
    assert list((workspace / "generated").iterdir()) == []
    assert researcher.answers == [] and coder.answers == []


def test_row3_not_found_without_file(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_NOT_FOUND, [NOT_FOUND])
    assert run_crew.main(TASK) == 0
    assert (len(researcher.calls), len(coder.calls)) == (2, 1)
    assert list((workspace / "generated").iterdir()) == []


def test_row4_not_found_but_file_written(workspace, fake_llms, capsys):
    fake_llms(RESEARCHER_NOT_FOUND, [tool_call("write_generated", path=TEST_FILE, content=TEST_CODE), NOT_FOUND])
    assert run_crew.main(TASK) == 1
    assert (f"Отказ кода: search_status not_found, а файл {TEST_FILE} записан в этом запуске."
            in printed(capsys))


def test_row5_final_not_json(workspace, fake_llms, capsys):
    text = "тест записан"
    coder = fake_llms(RESEARCHER_FOUND, [*coder_found()[:2], text, text, text, text])[1]
    assert run_crew.main(TASK) == 1
    assert "Отказ формата: итог не удалось привести к контракту (ConverterError)." in printed(capsys)
    assert len(coder.calls) == 6 and coder.answers == []  # итог и три вызова конвертера
    assert (workspace / TEST_FILE).is_file()  # файл остаётся человеку


def test_row6_model_failure(workspace, fake_llms, capsys):
    down = [ConnectionError("Failed to connect to OpenAI API: Connection error.") for _ in range(3)]
    researcher, coder = fake_llms(down, [])
    assert run_crew.main(TASK) == 1
    lines = [line for line in printed(capsys) if line.startswith("Сбой запуска:")]
    assert lines and "Failed to connect to OpenAI API: Connection error." in lines[0]
    assert len(researcher.calls) == 3  # агент повторил задачу дважды
    assert coder.calls == []
```

Строки, которых нет в коде выше:

| Сценарий | Ответы | Ожидаемый исход | Проверено |
|---|---|---|---|
| Пары нет в схеме | Исследователь — `RESEARCHER_FOUND`; Кодер — `coder_found()`, но итог `result(test_cases=[{…, "path": "/nope", …}])` | Код 1, строка начинается `Отказ кода: пары GET /nope нет в схеме` | Курсом, в обоих форматах |
| Сбой один раз, затем ответ | Исследователь — `[ConnectionError(...), *RESEARCHER_FOUND]`; Кодер — `coder_found()` | Код 0; Исследователь вызван 4 раза, Кодер — 3 | Курсом, в обоих форматах |
| Сбой — `TimeoutError` из `call` | Исследователь — `[TimeoutError()]` | Код 1, строка `Crew не уложилась в 900 с на задачу агента: результат не получен.`; вызов один: CrewAI принимает это за лимит задачи и не повторяет | Курсом, в обоих форматах |
| `id: null` (Г5: значение вычисляет сервер) | Исследователь — `RESEARCHER_FOUND`; Кодер — как в `test_row5_final_not_json`: `[*coder_found()[:2], result(test_cases=[{…, "expected_fields": [{"field": "id", "value": None}], …}])]`, остальные поля тест-кейса — как в `result()` | Код 0: форма пропускает `null`, ловит человек; файл записан, обе очереди израсходованы. Ловите `null` кодом (решение в разделе 1) — код 1 и ваша строка `Отказ кода: …` | Код 0 — прогоном инструкции, вызов функций |

Не совпало — запишите в PR, что получилось.

Navigator по каждому тесту сверяет со строкой раздела 2: ответы, исход, «Что проверяет тест». Исход в вашей строке другой — сначала запустите тест; получилось как в строке — оставьте, как в коде выше — запишите, что поправить в строке раздела 2: строку правят в шаге 5.3, там же — запись в ADR 006.

Запустите и закоммитьте. Пара 1 до сведения запускает только свой файл: тесты пары 2 приходят в ветку в своё время, и их исход здесь не нужен:

```bash
python -m pytest tests_crew/test_reliability.py -q
git add tests_crew/test_reliability.py
git commit -m "test: add crew tests for refusals and model failure"
git push
```

**Как понять, что получилось.** `6 passed` (если у вас пять строк из этих — `5 passed`; маршрут одной машины на занятии — `3 passed`: строки 1, 2 и 6; свои строки по образцу — `passed` больше) и `попыток сетевого подключения: 0 []`. Отказ проверяется строкой, сбой — числом вызовов.

**Если не получилось**

- `test_row5_final_not_json`: вызовов меньше 6 или строка другая — проверьте, что в каркасе у `FakeLLM` есть `supports_function_calling()`; без него конвертер не вызывает LLM.
- `test_row6_model_failure`: вызовов 1, а не 3 — сбой изображает `TimeoutError`, а не `ConnectionError`; или у агентов задан `max_retry_limit`. Его не задавайте: на значение по умолчанию опираются этот тест и счёт «9 запросов».
- Тест прошёл, а строки раздела 2 говорят иное — верьте запуску, строку раздела 2 поправьте в шаге 5.3.
- `rejected` при `git push` — `git pull --rebase`, затем `git push`.

> **Стоп-точка (00:50)** — преподаватель: объявите смену ролей в обеих парах. Отметьте команды, у которых нет ни одного коммита `test:`.

### Шаг 2.3 (пара 1): Строки «`linter_result` лжёт» и правило `not_found` — красные до сведения (15 мин)

**Зачем это нужно.** Эти строки раздела 2 помечены «сейчас код 0 — тест красный до практики 6»: проверку пишет пара 2 в шаге 2.5. Тест под нынешнее поведение не подгоняется — он красный, пока кода нет, и позеленеет на сведении.

**Что сделать**

1. Допишите тест строки «`linter_result` лжёт» (Г3 раздела 1). Кодер пишет файл с импортами не по порядку, настоящий `run_linter` отвечает `I001`, а итог говорит «замечаний нет». У «Заметок» такой строки в разделе 2 может не быть — проверка `linter_result` обязательна всем: добавьте тест сейчас с номером следующей свободной строки вашего раздела 2 (строки 7 и 8 заняты — `test_row9_linter_result_lies`), а саму строку раздела 2 — в шаге 5.3. Ниже и на стоп-точке тест узнают по концу имени — `_linter_result_lies`, номер у вас может быть другим.

```python
def test_row7_linter_result_lies(workspace, fake_llms, capsys):
    wrong_order = TEST_CODE.replace(
        "from fastapi.testclient import TestClient\nfrom main import app\n",
        "from main import app\nfrom fastapi.testclient import TestClient\n",
    )
    coder = fake_llms(RESEARCHER_FOUND, coder_found(wrong_order))[1]
    assert run_crew.main(TASK) == 1
    assert "I001" in str(coder.calls)  # ответ настоящего run_linter
    assert any(line.startswith("Отказ кода: linter_result") and "I001" in line for line in printed(capsys))
```

2. Строка правила `not_found` при непустом `test_cases` (строка П раздела 1). Решение команды записано в разделе 1: «отказ кода» — первый вариант, «заметит человек» — второй. Пара 2 добавит правило в шаге 2.5, только если у вас «отказ кода».

```python
def test_row8_not_found_with_test_cases(workspace, fake_llms, capsys):
    fake_llms(RESEARCHER_NOT_FOUND, [result(search_status="not_found", test_file="", note="эндпоинта нет")])
    assert run_crew.main(TASK) == 1
    assert "Отказ кода: search_status not_found, а test_cases не пуст." in printed(capsys)
```

   Вариант «заметит человек»: вместо двух последних строк — `assert run_crew.main(TASK) == 0`. Этот тест зелёный сразу.

   Правило П уже стоит в слоте `check_result` с практики 5 («Закончили раньше?», свой текст и свой тест в `tests/test_team_contract.py`)? Тогда в последнем `assert` замените строку на ту, что печатает ваша проверка: `Отказ кода: <ваш текст>.` (текст — в `ai/crew_result.py`: `grep -n "not_found" ai/crew_result.py`). Тест зелёный сразу, пара 2 правило не добавляет (шаг 2.5, п. 4).

3. Запустите **до** `git pull`, сохраните последние строки вывода для описания PR («красное до кода») и закоммитьте:

```bash
python -m pytest tests_crew/test_reliability.py -q
git add tests_crew/test_reliability.py
git commit -m "test: add crew tests for linter_result before check"
git pull --rebase
git push
```

**Как понять, что получилось.** До `git pull`: строка `FAILED tests_crew/test_reliability.py::test_row7_linter_result_lies` (номер в имени — ваш). Итог на проверочном репозитории (восемь тестов; у вас строк меньше — меньше и `passed`): правило П «отказ кода» — ещё `FAILED … test_row8…` и `2 failed, 6 passed`; «заметит человек» или правило П с практики 5 уже в слоте — `1 failed, 7 passed`. Падение — `assert 0 == 1`: код пока возвращает 0. Если пара 2 уже отправила проверку и вы её подтянули, тест зелёный сразу: запишите это в PR, это не ошибка.

**Если не получилось**

- `I001` нет в `coder.calls` — `run_linter` вызван не на том файле: путь в `tool_call("run_linter", …)` должен совпадать с путём `write_generated`.
- Тест `…_linter_result_lies` упал не на `assert 0 == 1`, а раньше — прочитайте первую строку `E` и сверьте ответы с тестом строки 1.
- `ModuleNotFoundError: No module named 'ai.llm_errors'` и `Interrupted: 1 error during collection` — запущен весь каталог `tests_crew`, а с `git pull` пришёл тест пары 2 раньше её кода. Запустите только свой файл, как в команде выше.

### Шаг 2.4 (пара 2, параллельно): Обязательные тесты `linter_result`, красный запуск, коммит (10 мин)

**Зачем это нужно.** Новая проверка кодом на этом занятии обязательна одна — `linter_result`. Курс закрепляет два случая: `ruff` чист — код 0; `ruff` нашёл замечания, а поле говорит, что их нет, — «Отказ кода». Что ещё считать расхождением, решает правило вашей команды из раздела 1 `docs/reliability.md`.

**Что сделать**

1. Файла `tests/test_team_contract.py` нет — создайте его с текстом ниже целиком. Есть (вы писали свои проверки на практике 5) — допишите в него константы и функции, которых там нет, импорты — в начало файла. Два теста ниже не меняйте:

```python
"""Тесты команды к своим строкам контракта. Два первых — обязательные тексты курса (практика 6)."""

import os
import time
from types import SimpleNamespace

from ai.crew_result import CrewResult, run_and_check

SCHEMA = {"paths": {"/version": {"get": {}}}}
TEST_FILE = "generated/test_version.py"
CLEAN = "from fastapi.testclient import TestClient\nfrom main import app\n\n\ndef test_version():\n    assert TestClient(app)\n"
UNUSED_IMPORT = "import os\n" + CLEAN  # ruff: F401


def crew_result(linter_result):
    return CrewResult.model_validate({
        "search_status": "found",
        "test_file": TEST_FILE,
        "test_cases": [{
            "name": "test_version", "method": "GET", "path": "/version", "expected_status": 200,
            "expected_fields": [], "source": "main.py:47",
        }],
        "linter_result": linter_result,
        "note": "Проверяет GET /version.",
    })


def kickoff_writing(root, content, linter_result):
    """Как настоящий запуск: файл теста записан после начала запуска."""

    def kickoff():
        (root / "generated").mkdir(exist_ok=True)
        (root / TEST_FILE).write_text(content, encoding="utf-8")
        later = time.time() + 5
        os.utime(root / TEST_FILE, (later, later))
        return SimpleNamespace(pydantic=crew_result(linter_result), raw="сырой текст")

    return kickoff


def test_linter_clean_file_returns_0(tmp_path, capsys):
    assert run_and_check(kickoff_writing(tmp_path, CLEAN, "замечаний нет"), SCHEMA, root=tmp_path) == 0
    assert "Отказ" not in capsys.readouterr().out


def test_linter_findings_but_field_says_none_is_code_refusal(tmp_path, capsys):
    assert run_and_check(kickoff_writing(tmp_path, UNUSED_IMPORT, "замечаний нет"), SCHEMA, root=tmp_path) == 1
    out = capsys.readouterr().out
    assert "Отказ кода" in out
    assert "F401" in out
```

2. Запустите, сохраните последние строки вывода для описания PR («красное до кода») и закоммитьте:

```bash
python -m pytest -q tests/test_team_contract.py
git add tests/test_team_contract.py
git commit -m "test: add linter_result check tests before implementation"
git push
```

**Как понять, что получилось.** Строка `FAILED tests/test_team_contract.py::test_linter_findings_but_field_says_none_is_code_refusal` и итог `1 failed, 1 passed` (были свои тесты в файле — `passed` больше). Первый тест зелёный уже сейчас: проверки нет, код 0. `git log --oneline -1` показывает коммит `test: …`.

**Если не получилось.** `ImportError` или `NameError` — при дописывании в свой файл потерялся импорт: сверьте начало файла с текстом выше. Оба теста зелёные — проверка уже кем-то вставлена в `check_result`: `git log --oneline -- ai/crew_result.py`, запишите в PR.

### Шаг 2.5 (пара 2, параллельно): Проверка `linter_result` в слоте `check_result` (12 мин)

**Зачем это нужно.** Код проверяет то, что может пересчитать сам: он заново запускает `ruff` на файле теста и сравнивает с тем, что сказала модель. Вызовов модели это не добавляет. `ai/crew_result.py` практики 5 не меняется: новое — в слоте TODO, только добавленными строками.

**Что сделать**

1. Скопируйте каркас:

```bash
cp <клон курса>/templates/guardrails_example.py ai/guardrails.py
```

   PowerShell: `Copy-Item <клон курса>\templates\guardrails_example.py ai\guardrails.py`.

2. В `ai/crew_result.py` добавьте две строки, ничего не удаляя. Импорт — строкой **выше** `from ai.tools.generated_files import assistant_root`:

```python
from ai.guardrails import linter_problems
```

   В `check_result` — строкой **ниже** `# TODO по вашему контракту: строки «отказ кода» из столбца «Что при нарушении».`, перед `return problems`:

```python
    problems.extend(linter_problems(result, root))  # практика 6: linter_result против ruff
```

3. Navigator сверяет `SAYS_CLEAN` в `ai/guardrails.py` со строкой «Проверка `linter_result` кодом» раздела 1 `docs/reliability.md`: какие тексты поля значат «замечаний нет». Кортеж шире вашей строки (в нём есть, например, `"нет"` и `"all checks passed!"`) — это не расхождение: каждый текст из кортежа код сверяет с `ruff`, лишний текст делает проверку только строже; кортеж оставьте. Расхождение — текст из вашей строки, которого нет в кортеже (допишите его в кортеж, пометка `TODO по вашему правилу`), или текст в кортеже, который у вас значит «замечания есть» (уберите). `"замечаний нет"` не убирайте: на нём стоят тесты шага 2.4. Строку раздела 1 сейчас не правьте — её приводят к кортежу в шаге 5.3.
4. Правило П: в разделе 1 у строки П — «отказ кода»? Тогда импорт — `from ai.guardrails import linter_problems, not_found_problems`, в слот — ещё строка `problems.extend(not_found_problems(result))`, а в `tests/test_team_contract.py` — тест (в импорт `from ai.crew_result` добавьте `check_result`):

```python
def test_not_found_with_test_cases_is_code_refusal(tmp_path):
    result = crew_result("замечаний нет").model_copy(update={"search_status": "not_found", "test_file": ""})
    assert check_result(result, SCHEMA, time.time(), tmp_path) == ["search_status not_found, а test_cases не пуст"]
```

   Правило П уже стоит в слоте с практики 5 (своим текстом и со своим тестом в `tests/test_team_contract.py`) — `not_found_problems` не подключайте и этот тест не добавляйте: свой тест у вас уже есть, а вторая проверка того же правила напечатает двойную строку отказа. Свои строки практики 5 не удаляйте.

5. В `docs/result-contract.md` у строки `linter_result`, в столбце «Что при нарушении», ту часть, где сказано, кто ловит «замечаний нет» при замечаниях `ruff` (обычно «заметит человек …»), замените на `отказ кода (практика 6)`. Остальное в ячейке (например, «Не строка — отказ формата») оставьте; ячейка пуста — запишите только `отказ кода (практика 6)`.
6. Запустите и закоммитьте:

```bash
python -m pytest -q
git diff --stat ai/crew_result.py
git add ai/guardrails.py ai/crew_result.py docs/result-contract.md tests/test_team_contract.py
git commit -m "feat: check linter_result against ruff in check_result"
git push
```

**Как понять, что получилось.** `python -m pytest -q` — число из шага 1.3 плюс 2 (с правилом П этого шага — плюс 3; правило П с практики 5 — плюс 2), без `failed`: 42 обязательных теста `tests/test_crew_result.py` практики 5 не тронуты. `git diff --stat` до коммита — `1 file changed, 2 insertions(+)` (с правилом П этого шага — 3; правило П с практики 5 — 2), без `deletions(-)`. На Windows `tests/` теперь идёт на 7–9 секунд дольше: это `ruff` на каждом файле теста.

**Если не получилось**

- `ImportError: cannot import name 'linter_problems'` — каркас скопирован не в `ai/guardrails.py`.
- Упал обязательный тест `tests/test_crew_result.py` — правка задела строки каркаса: `git diff ai/crew_result.py` должен показывать только строки с `+`. Верните удалённое: `git restore ai/crew_result.py` и вставьте строки заново.
- `Отказ кода: linter_result не проверен: ruff не запустился` — `ruff` не найден в окружении помощника: `python -m pip install -r requirements.txt`.
- `test_tests_do_not_import_crewai` упал — в `ai/guardrails.py` появился импорт CrewAI. Его там быть не должно.

### Шаг 2.6 (пара 2, параллельно): Повторы, таймаут и совет человеку (20 мин)

**Зачем это нужно.** Раздел 3 вашего `docs/reliability.md`, решение курса: повторы уже есть у библиотеки `openai` (`max_retries`) и у агента CrewAI (задача повторяется ещё 2 раза), их надо сделать явными и проверяемыми; свой цикл повторов вокруг `kickoff` не пишется — попытки перемножатся. Запасной путь — сообщение, код 1 и совет человеку. Строки `run_and_check` не меняются: совет печатается после них. Справка — [«Повторы вызова модели в версии курса»](materials-6.md#справка-повторы-вызова-модели-в-версии-курса).

**Что сделать**

1. Тесты раньше кода. Создайте `tests/test_llm_errors.py` (без CrewAI — в `tests/`):

```python
"""Обязательные тесты курса: совет человеку по сбою вызова модели (Л1, Л2, Л5). Без CrewAI."""

import pytest

from ai.llm_errors import (
    NO_CLOUD,
    NO_OLLAMA,
    RATE_LIMIT,
    TIMEOUT,
    TIMEOUT_CLOUD,
    advice,
)


def chained(outer: str, inner: Exception) -> Exception:
    """Исключение с причиной, как его поднимает CrewAI: outer from inner."""
    try:
        try:
            raise inner
        except Exception as exc:
            raise RuntimeError(outer) from exc
    except RuntimeError as exc:
        return exc


CONNECTION = "Task execution failed: Failed to connect to OpenAI API: Connection error."
TIMED_OUT = "Task execution failed: Failed to connect to OpenAI API: Request timed out."


@pytest.mark.parametrize(
    ("exc", "provider", "tip"),
    [
        (RuntimeError(CONNECTION), "ollama", NO_OLLAMA),
        (RuntimeError(TIMED_OUT), "ollama", TIMEOUT),
        (RuntimeError("Task execution failed: Error code: 429 - {'error': {'message': 'Rate limit exceeded'}}"), "cloud", RATE_LIMIT),
        (chained("Task execution failed", ConnectionError("Failed to connect to OpenAI API: Connection error.")), "ollama", NO_OLLAMA),
        (RuntimeError("Task execution failed: Error code: 503 - {'error': {'message': 'stub'}}"), "ollama", None),
        (RuntimeError(CONNECTION), "cloud", NO_CLOUD),
        (RuntimeError(TIMED_OUT), "cloud", TIMEOUT_CLOUD),
    ],
    ids=["l1", "l2", "l5", "l1-cause", "503", "l1-cloud", "l2-cloud"],
)
def test_advice(exc, provider, tip):
    assert advice(exc, provider) == tip
```

   Запустите, сохраните последние строки для PR и закоммитьте. `git push` здесь не делайте: тесты уйдут в ветку вместе с кодом в п. 6, порядок коммитов при этом сохранится, а пара 1 не получит тесты без модуля `ai.llm_errors`:

```bash
python -m pytest -q tests/test_llm_errors.py
git add tests/test_llm_errors.py
git commit -m "test: add LLM advice tests before implementation"
```

   Ожидаемо: `E   ModuleNotFoundError: No module named 'ai.llm_errors'`, `ERROR tests/test_llm_errors.py`, `1 error in …s`.

   Второй файл — `tests_crew/test_llm_failures.py` (загружает CrewAI — в `tests_crew/`). Ему нужен `tests_crew/conftest.py` пары 1: `git pull --rebase` (с `--rebase`: у вас уже есть неотправленный коммит), затем `ls tests_crew/conftest.py` (PowerShell: `Test-Path tests_crew\conftest.py`). Файла нет — пропустите этот файл: его создаст машина сведения (шаг сведения, п. 2). Есть — создайте файл с текстом ниже и закоммитьте его отдельно, тоже без `git push`:

```python
"""Сбои вызова модели: повторы и таймаут в get_llm(), совет человеку после «Сбой запуска»."""

import pytest
from pydantic import SecretStr

from ai import llm_factory, run_crew
from ai.llm_errors import NO_OLLAMA

TASK = ["python -m ai generate-tests", "Нужен тест: GET /version отвечает 200, в ответе version"]


@pytest.mark.parametrize("provider", ["ollama", "cloud"])
def test_get_llm_takes_retries_and_timeout_from_settings(monkeypatch, provider):
    monkeypatch.setattr(llm_factory.settings, "llm_provider", provider)
    monkeypatch.setattr(llm_factory.settings, "cloud_model", "test-model")
    monkeypatch.setattr(llm_factory.settings, "cloud_api_key", SecretStr("test-key"))
    monkeypatch.setattr(llm_factory.settings, "llm_max_retries", 3)
    monkeypatch.setattr(llm_factory.settings, "llm_timeout_s", 120)
    llm = llm_factory.get_llm()
    assert (llm.max_retries, llm.timeout) == (3, 120)


def test_model_down_prints_advice(workspace, fake_llms, capsys, monkeypatch):
    monkeypatch.setattr(run_crew.settings, "llm_provider", "ollama")  # совет зависит от провайдера
    down = [ConnectionError("Failed to connect to OpenAI API: Connection error.") for _ in range(3)]
    researcher = fake_llms(down, [])[0]
    assert run_crew.main(TASK) == 1
    lines = capsys.readouterr().out.splitlines()
    assert any(line.startswith("Сбой запуска:") for line in lines)
    assert NO_OLLAMA in lines  # совет Л1 после строки run_and_check
    assert len(researcher.calls) == 3
```

```bash
git add tests_crew/test_llm_failures.py
git commit -m "test: add crew tests for LLM failures before implementation"
```

2. Настройки. В `ai/config.py` строками ниже `llm_temperature` (значения задаются в `.env`):

```python
    llm_max_retries: int = 2  # повторы одного запроса к модели в библиотеке openai (практика 6)
    llm_timeout_s: float = 300  # ожидание ответа на один запрос, с: 3 x LLM_TIMEOUT_S >= MAX_TASK_SECONDS
```

   В `.env.example` — две строки `LLM_MAX_RETRIES=2` и `LLM_TIMEOUT_S=300` под строкой `LLM_TEMPERATURE=…` (её нет — в конец файла). В разделе 3 `docs/reliability.md` у команды другие числа (например, `timeout` 120 с) — в `.env.example` и в свой `.env` запишите их: из `.env.example` значения берёт каждый, кто собирает `.env`. `.env` у каждого участника свой и в git не идёт: остальные после `git pull` дописывают эти две строки в свой `.env` сами, иначе у них молча останутся умолчания `ai/config.py`. Умолчания в `ai/config.py` оставьте как выше: тесты задают значения сами, а CI модель не вызывает.

3. `ai/llm_factory.py` — ваш код практики 1. В **каждом** вызове `LLM(...)` (для Ollama и для облака) строками ниже `temperature=settings.llm_temperature,`, с тем же отступом, что у неё. Такой строки нет — добавьте эти две строки последними аргументами каждого `LLM(...)`:

```python
            max_retries=settings.llm_max_retries,
            timeout=settings.llm_timeout_s,
```

   Имя параметра — `max_retries`. `num_retries` — имя из другой библиотеки: в `crewai==1.15.22` оно уходит в запрос и ломает каждый вызов. Тест `test_get_llm_takes_retries_and_timeout_from_settings` проверяет обе ветки: `[ollama]` и `[cloud]`.

4. Совет человеку — каркас целиком:

```bash
cp <клон курса>/templates/retry_patterns.py ai/llm_errors.py
```

   PowerShell: `Copy-Item <клон курса>\templates\retry_patterns.py ai\llm_errors.py`. Navigator сверяет тексты `NO_OLLAMA`, `NO_CLOUD`, `TIMEOUT`, `TIMEOUT_CLOUD`, `RATE_LIMIT` со столбцом «Текст для человека» раздела 3 (Л1, Л2, Л5). `NO_CLOUD` и `TIMEOUT_CLOUD` — облачные варианты Л1 и Л2: отдельных строк для них в разделе 3 нет — оставьте текст каркаса или допишите свой в ячейку Л1 и Л2. Начало каждой строки задаёт курс, его не меняйте: `Локальная модель недоступна:`, `Облачный провайдер недоступен:`, `Модель не ответила`, `Лимит облачного провайдера`. По началу строку совета находят проверка шага 2.7 и описание PR. Текст после начала расходится с разделом 3 — замените его своим, тесты на него не завязаны.

5. `ai/run_crew.py`. Импорт — строкой ниже `from ai.crew_result import CrewResult, run_and_check`:

```python
from ai.llm_errors import advice
```

   В `main()` замените блок от `crew = build_crew(argv[1])` до `return code`. Было (практика 5, шаг 3.1):

```python
    crew = build_crew(argv[1])
    started = time.monotonic()
    code = run_and_check(
        crew.kickoff, schema, converter_errors=(ConverterError,), timeout_s=MAX_TASK_SECONDS
    )
    minutes = (time.monotonic() - started) / 60
    calls = crew.calculate_usage_metrics().successful_requests
    print(f"вызовов LLM: {calls}, время: {minutes:.1f} мин")
    return code
```

   Стало:

```python
    try:
        crew = build_crew(argv[1])
    except RuntimeError as exc:  # Л3: get_llm() не собрал LLM по .env
        print(f"Сбой запуска: {exc}")
        return 1
    failures = []

    def kickoff():
        try:
            return crew.kickoff()
        except Exception as exc:
            failures.append(exc)  # для совета человеку после строки run_and_check
            raise

    started = time.monotonic()
    code = run_and_check(
        kickoff, schema, converter_errors=(ConverterError,), timeout_s=MAX_TASK_SECONDS
    )
    minutes = (time.monotonic() - started) / 60
    calls = crew.calculate_usage_metrics().successful_requests
    print(f"вызовов LLM: {calls}, время: {minutes:.1f} мин")
    tip = advice(failures[0], settings.llm_provider) if failures else None
    if tip:
        print(tip)
    return code
```

   `settings` в `ai/run_crew.py` уже есть с практики 5 (предпроверка `fetch_schema(settings)`): совет зависит от провайдера — обрыв связи с облаком даёт тот же текст `Connection error`, что и Ollama, а советовать надо другое. Предпроверка схемы выше остаётся первой: без стенда человек по-прежнему сначала видит `Схема не получена…`. `max_iter=5` и `MAX_TASK_SECONDS = 900` не меняйте, `max_retry_limit` агентам не задавайте.

6. Запустите и закоммитьте:

```bash
python -m pytest -q
python -m pytest tests_crew -q
git grep -n num_retries
git add ai/config.py .env.example ai/llm_factory.py ai/llm_errors.py ai/run_crew.py
git commit -m "feat: explicit LLM retries and timeout, advice on failure"
git push
```

**Как понять, что получилось.** `python -m pytest -q` — число из шага 2.5 плюс 7 (на проверочном репозитории — `125 passed`). `python -m pytest tests_crew -q` — без `failed`: три теста `tests_crew/test_llm_failures.py`, если вы создали этот файл в п. 1, зелёные, тесты пары 1, если они уже здесь, — тоже (проверка шага 2.5 на этой машине есть). Если каталога `tests_crew/` на этой машине ещё нет (в п. 1 не было `conftest.py`), вторая команда печатает `ERROR: file or directory not found: tests_crew` — это ожидаемо, см. «Если не получилось». `git grep -n num_retries` ничего не печатает. `git push` отправил и коммиты `test:` из п. 1: во вкладке Commits они раньше этого коммита.

**Как выбирается `timeout`.** У агентов лимит задачи `MAX_TASK_SECONDS = 900`. Если 3 × `LLM_TIMEOUT_S` не меньше 900, зависший вызов кончится строкой `Crew не уложилась в 900 с на задачу агента: результат не получен.` после 3 запросов, примерно через 3 × `LLM_TIMEOUT_S`: при 300 — около 15 минут. Если меньше — до 9 запросов и `Сбой запуска: … Request timed out.` с советом, примерно через 9 × `LLM_TIMEOUT_S`: при 120 — около 18 минут, при 290 — около 44. Вызов на CPU идёт 1–2 минуты: таймаут меньше этого даёт ложные сбои. Значение по умолчанию в каркасе — 300; своё число и причину — в ADR 006 (шаг 5.3).

**Если не получилось**

- `test_get_llm_takes_retries_and_timeout_from_settings`: `AttributeError: … has no attribute 'llm_max_retries'` — полей нет в `ai/config.py` (п. 2). `(2, None)` вместо `(3, 120)` — `max_retries=` и `timeout=` не переданы в `LLM(...)` (п. 3); упал только `[cloud]` или только `[ollama]` — не передали во второй `LLM(...)`.
- `test_model_down_prints_advice`: нет строки совета — в `main()` в `run_and_check` передан `crew.kickoff`, а не `kickoff` (п. 5).
- `ERROR: file or directory not found: tests_crew` и `no tests ran` — каталога `tests_crew/` на этой машине ещё нет (в п. 1 не было `conftest.py`; на маршруте одной машины шаг 2.1 ещё впереди). Это не ошибка: тесты Crew запустит машина сведения (шаг сведения, п. 2) или шаг 2.1, коммит и `git push` п. 6 делайте как написано. `fixture 'workspace' not found` — `tests_crew/test_llm_failures.py` создан без `tests_crew/conftest.py`: `git pull` или шаг сведения, п. 2.
- `TypeError: … got an unexpected keyword argument 'num_retries'` — опечатка в имени параметра: `max_retries`.

### Шаг 2.7 (пара 2, параллельно): Два сбоя без модели (13 мин)

**Зачем это нужно.** Definition of Done требует: при недоступной модели — понятная ошибка, а не stack trace. Сегодня вы видите это сами: Ollama не отвечает (Л1) и пустой ключ облака (Л3). Модель не вызывается: в Л1 адрес Ollama — порт 1, на нём никого нет.

**Что сделать.** На машине пары 2, стенд бэкенда поднят или работает запасной путь со схемой из файла ([шаг 1.3 практики 5](practice-5.md#шаг-13-стенд-и-адрес-на-машине-crew-10-мин)). Без схемы оба запуска закончатся раньше: `Схема не получена, Crew не запущена: …`. Переменные задаются внутри Python, поэтому одна команда работает в обеих оболочках и не меняет ваш `.env`.

Git Bash:

```bash
export PYTHONUTF8=1
python -c "import os, sys; os.environ['LLM_PROVIDER'] = 'ollama'; os.environ['OLLAMA_BASE_URL'] = 'http://127.0.0.1:1'; from ai.__main__ import main; sys.exit(main(['ai', 'generate-tests', 'test: GET /version returns 200']))" 2>&1 | tee ai/traces/run-p6-l1.log
echo ${PIPESTATUS[0]}
grep -n -E "Сбой запуска|Локальная модель|Traceback" ai/traces/run-p6-l1.log
python -c "import os, sys; os.environ['LLM_PROVIDER'] = 'cloud'; os.environ['CLOUD_API_KEY'] = ''; from ai.__main__ import main; sys.exit(main(['ai', 'generate-tests', 'test: GET /version returns 200']))" 2>&1 | tee ai/traces/run-p6-l3.log
echo ${PIPESTATUS[0]}
```

PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
python -c "import os, sys; os.environ['LLM_PROVIDER'] = 'ollama'; os.environ['OLLAMA_BASE_URL'] = 'http://127.0.0.1:1'; from ai.__main__ import main; sys.exit(main(['ai', 'generate-tests', 'test: GET /version returns 200']))" 2>&1 | Tee-Object -FilePath ai\traces\run-p6-l1.log
$LASTEXITCODE
Select-String -Path ai\traces\run-p6-l1.log -Pattern "Сбой запуска","Локальная модель","Traceback"
python -c "import os, sys; os.environ['LLM_PROVIDER'] = 'cloud'; os.environ['CLOUD_API_KEY'] = ''; from ai.__main__ import main; sys.exit(main(['ai', 'generate-tests', 'test: GET /version returns 200']))" 2>&1 | Tee-Object -FilePath ai\traces\run-p6-l3.log
$LASTEXITCODE
(Get-Content ai\traces\run-p6-l1.log) | Set-Content -Encoding utf8 ai\traces\run-p6-l1.log
(Get-Content ai\traces\run-p6-l3.log) | Set-Content -Encoding utf8 ai\traces\run-p6-l3.log
```

Код возврата смотрите командой сразу после запуска: следующая команда его затрёт. В Git Bash обычный `$?` после `| tee` показывает код `tee`, поэтому — `${PIPESTATUS[0]}`.

Закоммитьте логи:

```bash
git add ai/traces/run-p6-l1.log ai/traces/run-p6-l3.log
git commit -m "chore: add failure runs without model"
git push
```

**Как понять, что получилось.** Л1: код `1`; после импорта CrewAI и нескольких секунд попыток `grep` находит две строки и не находит `Traceback`:

```
Сбой запуска: RuntimeError: Task execution failed: Failed to connect to OpenAI API: Connection error.
Локальная модель недоступна: Ollama не отвечает по адресу из OLLAMA_BASE_URL. Запустите Ollama или задайте LLM_PROVIDER=cloud.
```

Между ними — `Файл в generated/, если он записан, остаётся: проверьте его сами.` и `вызовов LLM: 0, время: 0.1 мин`. Выше и ниже — панели CrewAI, в том числе «LLM Error», строки `ERROR:root:Failed to connect to OpenAI API: Connection error.` и `An unknown error occurred`: это вывод CrewAI о попытках агента (панели «LLM Error» — по две на попытку), а не traceback. Сами 9 запросов идут внутри библиотеки `openai` и в выводе не видны. Ищите строку, а не смотрите на конец вывода. Вторая строка — ваш текст `NO_OLLAMA` (шаг 2.6, п. 4): с образцом выше должно совпасть начало `Локальная модель недоступна:`, дальше — текст вашей команды. Л3: код `1` и одна строка вместо 21 строки traceback:

```
Сбой запуска: LLM_PROVIDER=cloud, но CLOUD_MODEL или CLOUD_API_KEY пуст. Проверьте .env
```

Строки Л1 и Л3 и оба кода — в описание PR (шаг 5.1). Navigator сверяет их со строками Л1 и Л3 раздела 3: «Попыток» — 9 запросов у Л1 и 1 у Л3.

**Если не получилось**

- `Схема не получена, Crew не запущена: стенд не отвечает…` — стенда нет на этой машине: поднимите его или запасной путь шага 1.3 практики 5 и повторите.
- «Заметки»: `uvicorn` при старте стенда падает с `ModuleNotFoundError: No module named 'fastapi'` — окружение помощника на этой машине собрано без `requirements-generated.txt` практики 4: `python -m pip install -r requirements-generated.txt`, затем снова `uvicorn`.
- Л3 с traceback в 21 строку — правки `main()` шага 2.6 нет на этой машине: `git pull`.
- Л1 без строки «Локальная модель…» — нет совета: шаг 2.6, п. 5; строка `Сбой запуска` другая (например, `Error code: 503`) — на порту ответил кто-то другой: проверьте, что в команде порт `1`.
- Панель `Update Available` — CrewAI сообщает о новой версии. Не обновляйте: версия закреплена в `requirements.txt`. В PowerShell 5.1 строки stderr в логе выглядят как `NativeCommandError` — это не ошибка запуска.

### Закончили раньше?

- **Вариант ReAct** (пара 1). Тот же тест строки 1, ответы — текстом, как модель без вызова функций. Добавьте в `tests_crew/test_reliability.py` два помощника и тест; фикстура переключается параметром `react=True`:

```python
def react(action: str, **arguments) -> str:
    return f"Thought: вызываю {action}\nAction: {action}\nAction Input: {json.dumps(arguments, ensure_ascii=False)}"


def final(text: str) -> str:
    return f"Thought: готово\nFinal Answer: {text}"


def test_row1_found_react(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(
        [react("get_openapi_schema"), react("read_file", path="main.py"), final(RESEARCH_NOTE)],
        [react("write_generated", path=TEST_FILE, content=TEST_CODE), react("run_linter", path=TEST_FILE), final(result())],
        react=True,
    )
    assert run_crew.main(TASK) == 0
    assert researcher.answers == [] and coder.answers == []
```

- **«Заметки»** (пара 1): в начале `tests_crew/test_reliability.py` задайте свои `SCHEMA` и `BACKEND_FILES` (фикстура возьмёт их вместо каркасных) и замените `TASK`, `TEST_FILE`, `TEST_CODE`, `RESEARCH_NOTE`, `READ_MARK` (имя из вашего `main.py`, которое вернёт `read_file`) и тест-кейс в `result()` на `POST /notes` по своей строке 1. В `TEST_CODE` оставьте две строки импорта каркаса в том же порядке — `from fastapi.testclient import TestClient`, затем `from main import app`: их переставляет тест `…_linter_result_lies`. Текст своего файла из `generated/` практики 5 с `I001` сюда не берите: после сведения он даст `Отказ кода: linter_result «замечаний нет», а ruff нашёл I001 …` в строке 1 и в тестах по образцу, а `…_linter_result_lies` пройдёт впустую. Тексты отказов в тестах берут путь из `TEST_FILE` — их не меняйте. В своих тестах по образцу (например, строки «`id: null`») тест-кейс в `result()` тоже переведите на `POST /notes`, иначе — `Отказ кода: пары GET /version нет в схеме`. Затем `python -m pytest tests_crew -q` — без `failed`, отдельный коммит `test:`. До сведения на машине пары 1 красные только тесты `…_linter_result_lies` (и `…_not_found_with_test_cases` при правиле П «отказ кода») — как в шаге 2.3, это не поломка от замены констант; после сведения — без `failed`.
- **Строки Г2 и Г5 кодом** (пара 2) — если в разделе 1 у них «код»: функция в `ai/guardrails.py`, строка в слоте, тест в `tests/test_team_contract.py`.
- **Guardrail задачи** `Task(guardrail=…)` — по [справке курса](materials-6.md#справка-guardrail-задачи-в-crewai): отказ — повтор той же моделью, попытки кончились — «Сбой запуска». Курс его не требует.
- **Автоматическое переключение провайдера** — `switch_target()` в `ai/llm_errors.py`: только с решением в ADR 006, что уходит облачному провайдеру, и с тестом на моках (`tests/` — для `switch_target()`, `tests_crew/` — для `main()`).

### Не успеваете?

Минимум к 01:20: пара 1 — тесты строк «найден и записан», «Кодер не записал файл», «сбой модели» и «`linter_result` лжёт», остальные — дома. Пара 2 — шаги 2.4–2.6; шаг 2.7 — дома, выводы — в тот же PR.

> **Стоп-точка (01:20)** — преподаватель: объявите сведение кода. Команды, в которых у пары нет зелёного запуска своих тестов, — путь «Не успеваете?» блока 2. У пары 1 `FAILED` только у тестов, чьё имя кончается на `_linter_result_lies` и `_not_found_with_test_cases`, — норма, не отставание.

---

## Сведение кода двух пар (01:20–01:30)

### Шаг: всё — в `feature/reliability` на машине сведения (10 мин)

**Что сделать**

1. Обе пары отправляют коммиты: `git push`; отказ — `git pull --rebase`, затем `git push`. На машине сведения:

```bash
git pull
python -m pytest -q
python -m pytest tests_crew -q
```

2. Только если `tests_crew/test_llm_failures.py` в шаге 2.6 не создавался (на машине пары 2 не было `tests_crew/conftest.py`): создайте его сейчас текстом из шага 2.6, п. 1, и закоммитьте отдельным коммитом `test:`. Файл уже есть — пропустите этот пункт. Он идёт после кода — так и задумано: порядок «тесты раньше кода» проверяется по `tests/test_llm_errors.py`.

```bash
python -m pytest tests_crew -q
git add tests_crew/test_llm_failures.py
git commit -m "test: add crew tests for LLM failures"
git push
```

**Как понять, что получилось.** `python -m pytest -q` — число из шага 1.3 плюс 9 (плюс 10 с правилом П шага 2.5), без `failed`: на проверочном репозитории `125 passed`. `python -m pytest tests_crew -q` — без `failed`, строка «`linter_result` лжёт» позеленела: на проверочном репозитории `11 passed` — восемь тестов `test_reliability.py` (строк у вас меньше — меньше) и три `test_llm_failures.py`, и `попыток сетевого подключения: 0 []`.

**Если не получилось**

- Тест `…_linter_result_lies` всё ещё красный — нет двух строк шага 2.5 на этой машине (`git log --oneline -- ai/crew_result.py`) или правило `SAYS_CLEAN` не считает «замечаний нет» чистым ответом: сверьте с шагом 2.5, п. 3.
- Упал тест из `tests/test_crew_result.py`, `test_openapi_client.py`, `test_cli.py` или `test_invariants.py` — эти файлы менять нельзя: `git diff main -- tests/test_crew_result.py tests/test_invariants.py` (маршруты (б) и (б′): вместо `main` — `origin/feature/api-contract`).
- `CONFLICT` при `git pull` — обе пары правили один файл; оставьте строки обеих версий, как в шаге 1.2.

### Контрольные вопросы (2–3 мин, в пределах сведения)

Каждая пара отвечает другой на вопросы про её часть: пара 1 — на вопросы 4–6, пара 2 — на вопросы 1–3. Одна машина или одна пара — дома, после шага 2.3: Navigator задаёт Driver вопросы 1–3, на вопросы 4–6 роли меняются. Ответов в этом файле нет, проверка — ваша.

1. Почему тест строки «сбой модели» проверяет число вызовов фальшивой LLM, а не только код 1? Что он заметит, если агентам задать `max_retry_limit=0`?
2. Что сделает тест, если агент получит `LLM(…)` мимо `get_llm()`, а на ноутбуке работает Ollama?
3. Почему тесты Crew запускаются своей командой pytest, а не вместе с `tests/`?
4. Почему `linter_result` проверяет строка в `check_result`, а не guardrail задачи?
5. Сколько запросов к модели сделает помощник на один обрыв Ollama и почему свой цикл повторов вокруг `kickoff` не пишется?
6. При `LLM_TIMEOUT_S=300` чем и примерно через сколько минут закончится запуск, если модель зависла?

> **Стоп-точка (01:30)** — преподаватель: объявите смену ролей и начало блока 3.

---

## Блок 3. CI помощника (01:30–02:05)

### Шаг 3.1: Workflow и lint своего кода (10 мин)

**Зачем это нужно.** «Зелёный пайплайн» — job, который на каждый Pull Request проверяет код помощника без модели: lint, `tests/` и тесты Crew отдельными шагами. Реальных вызовов модели в CI нет: в нём нет ни Ollama, ни ключа.

**Что сделать** (на машине сведения).

1. Скопируйте шаблон:

```bash
mkdir -p .github/workflows
cp <клон курса>/templates/ci-assistant.yml .github/workflows/ci-assistant.yml
```

   PowerShell: `New-Item -ItemType Directory -Force .github\workflows`, затем `Copy-Item <клон курса>\templates\ci-assistant.yml .github\workflows\ci-assistant.yml`.

2. Прочитайте в паре комментарии в начале файла. Navigator сверяет с разделом 4 `docs/reliability.md`, строки 1–6: ставится только `requirements.txt`; два шага pytest в одном job; `generated/` вне lint; ключей, адресов модели и `secrets.` в файле нет. Python в CI — 3.12.
3. Команда шага lint — локально:

```bash
ruff check --extend-exclude generated .
```

4. Замечания — в вашем коде практик 1–5: правьте их сейчас. Частый случай — ``BLE001 Do not catch blind exception: `Exception` `` в Tool практики 1. Этот `except Exception` и есть безопасный возврат ошибки Tool из практики 1: Tool отдаёт ошибку агенту строкой, а не роняет запуск. Перехват не сужайте — оставьте его и допишите причину, как в `run_and_check` каркаса:

```python
    except Exception as exc:  # noqa: BLE001 — Tool возвращает ошибку агенту, а не падает
```

   Сужать класс исключения — только там, где в этом `try` нет безопасного возврата Tool. Что сделали — строкой в описании PR. Обязательные тесты курса и каркасы не правьте: в них замечаний нет.
5. Проверьте, как в CI: в job нет вашего `.env`. Отложите его на время двух команд pytest и верните (`.env` нет — первую и последнюю команды пропустите):

```bash
mv .env ../assistant.env.bak
python -m pytest -q
python -m pytest tests_crew -q
mv ../assistant.env.bak .env
```

   PowerShell: `Move-Item .env ..\assistant.env.bak`, те же две команды pytest, затем `Move-Item ..\assistant.env.bak .env`.
6. Закоммитьте:

```bash
git add .github/workflows/ci-assistant.yml
git commit -m "ci: add assistant workflow with lint, tests and crew tests"
git add -u ai/
git commit -m "style: fix ruff findings in assistant code"
git push
```

   Замечаний `ruff` не было — второй `git commit` ответит `nothing to commit`, это нормально.

**Как понять, что получилось.** `ruff check --extend-exclude generated .` печатает `All checks passed!`. Обе команды pytest без `.env` — без `failed`, те же числа, что на сведении. `.env` снова на месте: `ls .env` (PowerShell: `Test-Path .env` — `True`). `git status --short` пуст.

**Если не получилось**

- Без `.env` тест красный, с ним зелёный — тест берёт значение из вашего `.env`, а в CI его нет. Задайте значение в самом тесте (`monkeypatch.setenv` или `monkeypatch.setattr` на `settings`), как в тестах этого занятия.
- После правки `BLE001` упал тест Tool практики 1 — перехват сужен, и непредвиденная ошибка теперь вылетает из Tool. Верните `except Exception` с `# noqa: BLE001 — <причина>`.
- Замечание в `tests_crew/` или `tests/test_team_contract.py` — текст скопирован с ошибкой отступа или потерян импорт: сверьте с этим файлом.
- `E902 No such file or directory` — команда запущена не из корня помощника.
- Репозиторий помощника не на GitHub — шаблон рассчитан на GitHub Actions. Перенесите те же команды в CI своего хостинга (установка `requirements.txt`, `ruff check`, два шага pytest) и запишите это решение в ADR 006; job на занятии может не успеть — причина в описании PR.

### Шаг 3.2: Pull Request и первый job (15 мин, вместе с перерывом)

**Что сделать.** Откройте Pull Request `feature/reliability` → `main` помощника. Описание пока — одна строка «Описание — в конце занятия»; при маршрутах (б) и (б′) шага 1.2 первая строка — о коде практики 5 в этом PR. Откройте вкладку **Checks** PR (или Actions репозитория): workflow `CI assistant` с job `lint` и `test` запущен.

Job запущен — перерыв до 01:55. Первый job ставит зависимости без кэша: на проверочном репозитории весь запуск занял чуть больше минуты, у вас может идти дольше; следующие берут пакеты из кэша `pip`. Не делайте push во время перерыва: каждый push запускает job заново.

**Как понять, что получилось.** Во вкладке Checks у job `lint` и `test` — жёлтый кружок (идёт) или итог. Ссылка на PR скопирована.

**Если не получилось**

- Вкладки Checks нет, во вкладке Actions пусто — Actions выключены («Подготовка», п. 3), файл не в `.github/workflows/` или PR открыт не в `main` (шаблон запускается на PR в `main`).
- Во вкладке Actions кнопка «Enable Actions on this repository» — Actions в репозитории выключены. Нажмите её, затем на странице PR Close pull request и Reopen pull request: повторное открытие PR запускает job.
- `Invalid workflow file` — отступы YAML поломаны при копировании: скопируйте шаблон заново командой `cp`, а не через буфер обмена.

> **Стоп-точка (01:45)** — преподаватель: у каждой команды job должен идти. Объявите перерыв до 01:55. Отметьте команды без PR.

### Шаг 3.3: Итог job — время шагов и покрытие (10 мин)

**Что сделать.** Откройте job `test` во вкладке Checks. У каждого шага справа — время. Раскройте шаги `Fast tests (tests/, без CrewAI)` и `Crew tests (tests_crew/, фальшивая LLM)`. Как читать лог и где время шага — [GitHub Docs: Using workflow run logs](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs), раздел *Viewing logs to diagnose failures* (3 мин). Запишите на черновик для ADR 006 и PR:

- время шагов `Fast tests` и `Crew tests`;
- строку `TOTAL` в конце шага `Fast tests` и в конце шага `Crew tests` — образец и что они значат: [`templates/test-coverage-report.md`](../templates/test-coverage-report.md);
- строку `попыток сетевого подключения: 0 []` шага `Crew tests`;
- ссылку на job (адрес страницы).

**Как понять, что получилось.** У PR зелёная отметка у `lint` и `test`. В шаге `Crew tests` — `N passed, M warnings` (предупреждения CrewAI, норма; на проверочном репозитории — `11 passed, 209 warnings`) и строка `попыток сетевого подключения: 0 []`; последняя строка таблицы покрытия — `TOTAL` с процентом (на проверочном репозитории — 78 %). Меньше 40 % — запись в ADR 006, шаг 5.3; порога в CI нет.

**Если не получилось.** Красный шаг — раскройте его, найдите первую строку `FAILED`, `ERROR` или `error:` и строку Troubleshooting. Почините, `git push` — job запустится заново. Не зелёный к 02:05 — блок 4 идёт по графику, в описании PR — какой шаг красный и строка ошибки.

> **Стоп-точка (02:05)** — преподаватель: объявите блок 4. Отметьте команды, у которых job зелёный.

---

## Блок 4. Лучший тест в бэкенд (02:05–02:20)

### Шаг 4.1: Строка 7 раздела 4 и Draft PR или причина (15 мин)

**Зачем это нужно.** Результат помощника должен быть пригоден для Pull Request в бэкенд. Критерий «лучшего теста» — раздел 4, строка 7 вашего `docs/reliability.md`: тест прошёл у человека, значения сверены с кодом бэкенда, и он не дублирует тесты, которые команда написала в бэкенде на практике 6 «Конфигурирования». Дубль — не повод открывать PR; причина, записанная строкой, — полноценный результат.

**Что сделать.** Найдите свой случай.

| Случай | Что сделать |
|---|---|
| **«Заметки»** | В строках 7 и 8 раздела 4 — «не применяется: у «Заметок» нет репозитория и PR» (домашнее задание воркшопа 6). Шаг закончен; дальше — «Закончили раньше?» блока 2, пункт «Заметки» |
| **Практика 6 «Конфигурирования» ещё не прошла** | Сверка ниже, п. 1–2, по тому, что есть в бэкенде; PR — в домашнем задании, пункт 3 |
| **Свой бэкенд, практика 6 «Конфигурирования» прошла** | Пункты 1–3 ниже |

1. Тесты бэкенда и тест помощника рядом (из корня помощника). Первая команда переводит локальный бэкенд на основную ветку: на неделе 12 он часто стоит на ветке практики «Конфигурирования». При GitFlow — `develop` вместо `main`:

```bash
git -C ../<проект> switch main
git -C ../<проект> pull
grep -n -E "def test_|client\.(get|post|put|patch|delete)\(" ../<проект>/tests/*.py
grep -n -E "def test_|\.(get|post|put|patch|delete)\(" generated/test_*.py
```

   PowerShell: `git -C ..\<проект> switch main`, `git -C ..\<проект> pull`, затем `Select-String -Path ..\<проект>\tests\*.py -Pattern "def test_","client\.(get|post|put|patch|delete)\("` и `Select-String -Path generated\test_*.py -Pattern "def test_","\.(get|post|put|patch|delete)\("`. `switch` ответил `error: Your local changes … would be overwritten` — в бэкенде незакоммиченные правки практики «Конфигурирования»: закоммитьте их там или `git -C ../<проект> stash`.

2. Дубль — тест бэкенда делает тот же запрос (метод и путь) и проверяет тот же статус. После практики 6 «Конфигурирования» в бэкенде есть тесты каждого эндпоинта и `/health` с `200` и `503`: тест помощника к `GET /version` или `/health` почти наверняка дубль `test_version` или `test_health_…`. Запишите строку 7 раздела 4: `Какой тест: generated/test_<…>.py; дубль: <да — test_<…> в tests/<файл> бэкенда / нет>; PR: <открыт — ссылка / не открыт — причина>`. Строка 8 («Когда, кто»): кто из команды открыл PR и когда, или «не открывается: дубль» / «после практики 6 «Конфигурирования», домашнее задание».
3. Дубля нет, тест прошёл у человека (`python -m pytest generated -q`), значения сверены с кодом. Человек — не помощник — переносит тест в бэкенд по `CONTRIBUTING.md` бэкенда. Имя ветки — по шаблону вашего `CONTRIBUTING.md` (в «Конфигурировании» это `<тип>/<кратко>`), ниже — пример:

```bash
cd ../<проект>
git switch -c feature/assistant-test-<эндпоинт>
cp ../<проект>-assistant/generated/test_<…>.py tests/test_<…>.py
uv run pytest tests/test_<…>.py -q
uv run ruff check tests/test_<…>.py
uv run ruff format --check tests/test_<…>.py
uv run mypy .
```

   `<проект>-assistant` — имя каталога вашего помощника рядом с бэкендом. Poetry — `poetry run` вместо `uv run`; ни `uv`, ни Poetry — активируйте окружение бэкенда и запускайте те же команды без `uv run`. PowerShell: `Copy-Item ..\<проект>-assistant\generated\test_<…>.py tests\test_<…>.py`, остальное так же. Как запускать тесты бэкенда локально (`DATABASE_URL`, база) — раздел «Как запустить тесты локально» `CONTRIBUTING.md` бэкенда. `generated/conftest.py` помощника не переносится: тест собирается pytest-конфигурацией бэкенда. Замечания `ruff` и `mypy` правит человек (обычно порядок импортов `I001` и аннотации `-> None`). Затем `git add`, `git commit -m "test: add <что проверяет> from assistant"`, `git push -u origin feature/assistant-test-<эндпоинт>` и **Draft** Pull Request в `main` бэкенда (GitFlow — в `develop`). Что такое Draft PR — [GitHub Docs: Pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests), раздел *Draft pull requests* (2 мин). Вернитесь в корень помощника (в PowerShell так же):

```bash
cd ../<проект>-assistant
```


4. Закоммитьте `docs/reliability.md` в помощнике:

```bash
git add docs/reliability.md
git commit -m "docs: record best test for backend"
git push
```

**Как понять, что получилось.** В строке 7 раздела 4 — тест, дубль да / нет и ссылка на Draft PR или причина. `git -C ../<проект> status --short` пуст. CI бэкенда на Draft PR запустится сам: его итог — в описание PR помощника, если успеете, иначе дома.

**Если не получилось**

- `grep: ../<проект>/tests/*.py: No such file or directory` — в бэкенде нет `tests/`: практика 6 «Конфигурирования» ещё не прошла — второй случай таблицы.
- Тест упал в бэкенде, а в помощнике проходил — в помощнике тест импортирует приложение через `generated/conftest.py`, в бэкенде — через `pythonpath` в `pyproject.toml` и `.env` бэкенда. Причину — строкой 7, PR не открывайте.
- `ruff` бэкенда нашёл замечания — их правит человек в файле в бэкенде; генерировать тест заново не нужно.
- `python -m pytest generated -q` в помощнике: `ModuleNotFoundError: No module named 'sqlalchemy'` (или другой пакет бэкенда) — после практики 6 «Конфигурирования» у бэкенда новые зависимости. Допишите пакет в `requirements-generated.txt` помощника и `python -m pip install -r requirements-generated.txt`; бэкенд не правится.
- `git add` ответил `fatal: pathspec 'docs/reliability.md' did not match any files` — вы ещё в каталоге бэкенда: `cd ../<проект>-assistant`.

> **Стоп-точка (02:20)** — преподаватель: объявите блок 5 и назовите пары команд для peer review.

---

## Блок 5. PR, peer review, ADR (02:20–02:55)

### Шаг 5.1: Описание PR (8 мин)

**Что сделать.** В описании PR `feature/reliability` → `main` помощника:

- роли в блоках 1–5 и кто в какой паре;
- при маршрутах (б) и (б′) — первая строка о коде практики 5 в этом PR и строка, что `git diff --stat origin/feature/api-contract -- tests/test_crew_result.py tests/test_invariants.py` пуст;
- под заголовком `### Красное до кода` — последние строки красных запусков шагов 2.3, 2.4 и 2.6 (`failed` и `error` здесь — норма);
- под заголовком `### Зелёное на машине сведения` — последние строки обеих команд pytest со сведения (или из шага 3.1, п. 5), без `failed` и `error`;
- строки Л1 и Л3 шага 2.7 и коды возврата;
- ссылку на job, время шагов `Fast tests` и `Crew tests`, обе строки `TOTAL`;
- вывод `ruff check --extend-exclude generated .` и чем исправлены замечания (шаг 3.1);
- строку 7 раздела 4 и ссылку на Draft PR в бэкенд или причину.

Ссылку на PR — в общий чат курса.

**Как понять, что получилось.** Во вкладке Files changed есть `tests_crew/conftest.py`, `tests_crew/test_reliability.py`, `tests_crew/test_llm_failures.py`, `tests/test_team_contract.py`, `tests/test_llm_errors.py`, `ai/guardrails.py`, `ai/crew_result.py`, `ai/llm_errors.py`, `ai/llm_factory.py`, `ai/config.py`, `.env.example`, `ai/run_crew.py`, `.github/workflows/ci-assistant.yml`, `requirements.txt`, `.gitignore`, `ai/traces/run-p6-l1.log`, `ai/traces/run-p6-l3.log`, `docs/result-contract.md`, `docs/reliability.md`, `docs/adr/006-reliability-and-mocks.md`. Нет `.env`, `.chroma/`, `.coverage`. Маршрут одной машины и «Не успеваете?» — части файлов может не быть до домашнего задания: это записано в описании PR.

> **Стоп-точка (02:28)** — преподаватель: попросите команды отправить ссылку на PR в общий чат одним сообщением и начните peer review.

### Шаг 5.2: Peer review (12 мин)

Первые 7 минут — PR пары, комментарии в строках diff, следующие 5 — разбираете замечания к своему. Формула: **заметил → чем грозит → предлагаю**. Нужно не меньше трёх комментариев. Разделите чек-лист: участник 1 — пункты 1–4, участник 2 — пункты 5–8, участник 3 — пункты 9–10; пункт 11 — четвёртый участник, если он есть и успели.

**Чек-лист для проверки чужого PR**

- [ ] Нет `.env`, `.chroma/` и `.coverage` ни в Files changed, ни в коммитах.
- [ ] `tests/test_crew_result.py`, `tests/test_openapi_client.py`, `tests/test_cli.py` и `tests/test_invariants.py` в Files changed не появляются (маршруты (б) и (б′) — строка о `git diff` в описании PR).
- [ ] Коммит с `tests/test_team_contract.py` раньше коммита с `ai/guardrails.py`, коммит с `tests/test_llm_errors.py` раньше коммита с `ai/llm_errors.py` (сравнивайте время во вкладке Commits).
- [ ] В diff `ai/crew_result.py` только зелёные строки, ни одной красной.
- [ ] В `tests_crew/` не меньше пяти тестов (`Ctrl+F`: `def test_`); тест отказа проверяет текст строки (`Отказ кода:`), тест сбоя — число вызовов (`.calls`).
- [ ] В `ai/llm_factory.py` у каждого `LLM(` есть `max_retries=` и `timeout=`; `num_retries` нет нигде.
- [ ] В `ai/run_crew.py` нет `max_retry_limit` и цикла `for` или `while` вокруг `kickoff`; `max_iter=5` не изменён.
- [ ] В `.github/workflows/ci-assistant.yml` два шага pytest, `--extend-exclude generated`; нет `secrets.`, ключей и адреса модели.
- [ ] В описании PR: под «Зелёное на машине сведения» обе команды pytest без `failed`, строки Л1 и Л3 с кодом 1 и без `Traceback`, ссылка на job и `TOTAL`.
- [ ] В строке 7 раздела 4 `docs/reliability.md` — тест, дубль и PR или причина.
- [ ] Если успели и есть доступ к их репозиторию: в клоне их ветки обе команды pytest зелёные.

### Шаг 5.3: ADR 006 «Принято» и `docs/reliability.md` по факту (15 мин)

Navigator доводит `docs/adr/006-reliability-and-mocks.md` по [каркасу ADR 006](materials-6.md#каркас-adr-006-помощника) до статуса «Принято», Driver коммитит. Статус — «Принято», в «Дате» — сегодняшняя дата. В разделе «Решение» строки каркаса «Новая проверка кодом: … Правило not_found …» и «Наши значения: max_retries = …, timeout = … с. Автоматическое переключение …» **замените** блоком ниже, остальные строки «Решения» оставьте ниже блока. Блок ставьте сразу под заголовком `## Решение` черновика, заголовок не повторяйте. Команда переписала эти две строки на воркшопе — замените строки с тем же смыслом (проверка `linter_result` и правило `not_found`; значения `max_retries` и `timeout`). В «Последствия» допишите две строки из конца блока. Остальные разделы — из черновика.

```markdown
## Решение
Проверка linter_result кодом: ai/guardrails.py, правило — <какие тексты поля считаются «замечаний нет»>.
Правило not_found при непустом test_cases: <отказ кода / заметит человек>.
Наши значения: max_retries = <N> (LLM_MAX_RETRIES), timeout = <T> с (LLM_TIMEOUT_S);
3 × <T> = <…> с <не меньше / меньше> MAX_TASK_SECONDS = 900: зависший вызов кончится <строкой
«Crew не уложилась в 900 с» через ≈ <…> мин / строкой «Сбой запуска» с Request timed out и советом через ≈ <…> мин>.
Повторы при сбое (Definition of Done, раздел 6): вызов LLM — библиотека openai max_retries раз и агент CrewAI
ещё 2 раза, до 9 запросов; запрос схемы стенда — повтор в get_openapi_schema (практика 5); у других Tools
своих повторов нет.
Сбои без модели (шаг 2.7): Л1 — код <…>, <строка совета>; Л3 — код <…>, одна строка.
Job CI <ссылка>: lint — <зелёный / красный: …>; шаг tests/ — <…> с; шаг тестов Crew — <…> с.
Покрытие: tests/ — <N> %; tests/ и tests_crew/ — <M> % (строка TOTAL шага тестов Crew)<; меньше 40 % — что не покрыто: …>.
Автоматическое переключение: <нет / да — куда, при каких сбоях, тест — …>.

## Последствия
Тесты на моках не поймают: <строка блока 0: ответ и кто поймает>.
Минус: <например: тесты Crew на Windows идут до полутора минут; правило SAYS_CLEAN не видит «замечаний осталось» без кода правила>.
```

Приведите `docs/reliability.md` к факту: в разделе 1 строка «Проверка `linter_result` кодом» — тексты поля, как в `SAYS_CLEAN` (шаг 2.5, п. 3); в разделе 2 снимите пометки «сейчас код 0 — тест красный до практики 6», допишите строки, тесты которых появились в шагах 2.2–2.3 (например, «итог не JSON», «`linter_result` лжёт»), поправьте строки, исход которых разошёлся с запуском, в столбце «Что проверяет тест» — имя теста; в разделе 4, столбец «У нас», строки 3, 5 и 6 — каталог `tests_crew/` и команда, что проверяет lint-job, время job.

```bash
git add docs/adr/006-reliability-and-mocks.md docs/reliability.md
git commit -m "docs: accept ADR 006 with CI result"
git push
```

**Как понять, что получилось.** В ADR 006 статус «Принято», числа `max_retries`, `timeout`, время шагов job, `TOTAL`, строка «не поймают» и минус. Заполнителей нет: `Ctrl+F` по `<` и по `…` ничего не находит, в том числе строк каркаса `max_retries = …` и `**Дата:** …` (цитаты выводов пишите целиком, без многоточия). `Ctrl+F` в `docs/reliability.md` не находит «тест красный до практики 6». Job после этого push снова зелёный. Маршрут одной машины и «Не успеваете?»: часть тестов и шаг 2.7 ушли домой (у одной машины — тесты шага 2.3). У строки раздела 2, теста которой ещё нет, пометку снимите и имя теста в «Что проверяет тест» впишите дома, после теста — отдельным коммитом, как в абзаце «Одна машина» блока 2; в строке ADR «Сбои без модели (шаг 2.7)» пока напишите `дома (маршрут одной машины)` или `дома («Не успеваете?»)` — без заполнителей, дома замените её выводами.

---

## Итог (02:55–03:00)

Команда отвечает по чек-листу самопроверки: всё закрыто или что именно осталось. Незакрытое уходит в домашнее задание, в тот же PR.

> **Стоп-точка (02:55)** — преподаватель: соберите у команд ответ — закрыт ли чек-лист самопроверки (да / что осталось).

---

## Чек-лист самопроверки команды

**Репозиторий**

- [ ] `feature/reliability` ведёт код практики 5 и `docs/reliability.md`; PR в `main` открыт, ссылка в чате.
- [ ] `.env`, `.chroma/` и `.coverage` нет в diff; бэкенд помощником не менялся.

**Тесты**

- [ ] `tests_crew/conftest.py` из каркаса; в `tests_crew/` не меньше пяти тестов со всеми четырьмя исходами (код 0, Отказ формата, Отказ кода, Сбой запуска); отказ проверяется текстом строки, сбой — числом вызовов.
- [ ] `python -m pytest -q` и `python -m pytest tests_crew -q` — две команды, обе без `failed`; `tests/test_crew_result.py`, `test_openapi_client.py`, `test_cli.py`, `test_invariants.py` не менялись.
- [ ] Коммиты `test:` раньше кода: `tests/test_team_contract.py` — раньше `ai/guardrails.py`, `tests/test_llm_errors.py` — раньше `ai/llm_errors.py`.

**Надёжность**

- [ ] `ai/guardrails.py`; в `ai/crew_result.py` две добавленные строки — импорт и вызов в слоте TODO `check_result`, удалённых строк в diff нет; в `docs/result-contract.md` у `linter_result` — «отказ кода».
- [ ] `max_retries=` и `timeout=` в каждом `LLM(...)` из `AISettings`; `num_retries` нет; своего цикла вокруг `kickoff` нет.
- [ ] Л1 и Л3 без модели: код 1, без `Traceback`, строка совета у Л1 — в PR.

**CI и бэкенд**

- [ ] `.github/workflows/ci-assistant.yml`: lint и два шага pytest, только `requirements.txt`; job зелёный; время шагов и `TOTAL` — в PR.
- [ ] Строка 7 раздела 4: тест, дубль, Draft PR в бэкенд или причина.

**Документы**

- [ ] ADR 006 «Принято» с числами и минусом; `docs/reliability.md` по факту.
- [ ] Роли — в описании PR; не меньше трёх комментариев паре.

---

## Что сдаётся по итогам занятия

Одна **ссылка на Pull Request** `feature/reliability` → `main` в репозитории помощника, отправленная в общий чат до конца пары. В нём: тесты до кода, `tests_crew/` на фальшивой LLM, проверка `linter_result`, повторы и советы при сбое, два вывода сбоев без модели, workflow и зелёный job, ADR 006 «Принято», `docs/reliability.md` по факту, ссылка на Draft PR в бэкенд или причина, комментарии соседней команды. Незаконченное доделывается дома в тот же PR.

---

## Troubleshooting

| Симптом | Вероятная причина | Что сделать |
|---|---|---|
| `fixture 'workspace' not found` или `'fake_llms' not found` | Каркас не в `tests_crew/conftest.py`; на этой машине нет коммита пары 1 | Шаг 2.1, п. 1; `git pull` |
| `test_tests_do_not_import_crewai` упал | Тест Crew в `tests/`, импорт CrewAI в `ai/guardrails.py` или `ai/llm_errors.py`, одна команда на оба каталога | Тесты Crew — только в `tests_crew/`; команды — две |
| `тест пытался выйти в сеть: [...]` при teardown теста | Агент взял модель мимо `get_llm()`; Tool схемы пошёл на стенд (подмена `fetch_schema` не сработала); CrewAI обратился к PyPI или телеметрии | `llm=get_llm()` у каждого агента; каркас `conftest.py` без правок: переменные окружения и подмены в нём |
| `AssertionError: FakeLLM …: ответы закончились на вызове N` | Ответов в очереди меньше, чем вызовов: Tool вернул ошибку, итог не JSON (конвертеру нужны ещё 3 ответа) | Посмотреть последнее сообщение в `llm.calls`; дописать ответы |
| `IndexError: pop from empty list` | Агентов больше, чем списков в `fake_llms` | Третий список ответов |
| Тест «сбой» — вызовов 1 вместо 3 | Сбой изображает `TimeoutError`; задан `max_retry_limit` | `ConnectionError(...)`; `max_retry_limit` не задавать |
| `Отказ формата` вместо ожидаемого исхода | Итог Кодера — не JSON по `CrewResult` (опечатка в поле, `result()` изменён) | Сверить `result()` с минимумом практики 5 |
| На Windows тесты Crew падают десятками с `ConnectionRefusedError: сеть в тестах Crew запрещена` из `asyncio` | Старый сторож сети без разрешения `socketpair()` | Каркас `templates/pytest_llm_mock.py` из обновлённого клона курса |
| `Отказ кода: linter_result не проверен: ruff не запустился` | `ruff` не установлен в окружении | `python -m pip install -r requirements.txt` |
| `AttributeError: … has no attribute 'llm_max_retries'` | Нет полей в `ai/config.py` | Шаг 2.6, п. 2 |
| `TypeError: … unexpected keyword argument 'num_retries'` | Не то имя параметра | `max_retries` |
| Л3 — traceback в 21 строку | Нет `try` вокруг `build_crew()` | Шаг 2.6, п. 5 |
| `Схема не получена, Crew не запущена` в шаге 2.7 | Стенда нет | Стенд или запасной путь шага 1.3 практики 5 |
| `Сбой запуска: … Error code: 503` в Л1 | На порту ответил другой сервер | Порт `1` в команде |
| Job: `error: unrecognized arguments: --cov=ai` | `pytest-cov` нет в `requirements.txt` | Шаг 1.3 |
| Job: тест проходит локально, в CI падает | Тест зависит от вашего `.env`, `.chroma/` или незакоммиченного файла | Повторите без `.env`: шаг 3.1, п. 5. Значения — в самом тесте (`monkeypatch`); незакоммиченное — `git status --short` |
| Job: `ruff check` красный | Замечание в вашем коде | Шаг 3.1, п. 4 |
| Job не запускается | Actions выключены; PR не в `main`; файл не в `.github/workflows/` | «Подготовка», п. 3; шаг 3.2 |
| Job идёт долго в первый раз | Установка зависимостей без кэша | Ждать; следующие job — с кэшем `pip` |
| Панель `Update Available` при запуске CLI | CrewAI сообщает о новой версии | Не обновлять: `1.15.22` закреплена |
| `DeprecationWarning` сотнями в выводе тестов Crew | Предупреждения CrewAI | Норма; `filterwarnings = error` не ставить |

---

## Домашнее задание (СРС, 1,5–2 часа)

**Срок — до воркшопа 7.**

1. **Хвосты с пары (30–45 мин; маршрут одной машины — 45–60 мин).** Закройте замечания peer review, доделайте то, что ушло в «Не успеваете?» и маршрут одной машины (у одной машины — и контрольные вопросы после шага 2.3), ADR 006. Влейте PR в `main` помощника (одобряет участник, который не автор PR), job на последнем коммите зелёный. Влить нельзя — напишите в описании PR, что мешает.
2. **Один запуск Crew с моделью (10–26 мин машинного времени, обязательно).** После проверки `linter_result` и правок `get_llm()` поведение настоящего запуска меняется — увидеть это может только запуск. На машине с Ollama, стендом и индексом: сначала загрузите модель по [шагу 1.4 практики 5](practice-5.md#шаг-14-клон-курса-и-модель-на-машине-crew-8-мин) и дождитесь ответа — первый вызов после загрузки на CPU идёт дольше `LLM_TIMEOUT_S`. Затем — запуск:

   ```bash
   export PYTHONUTF8=1
   python -m ai generate-tests "Нужен тест: GET /version отвечает 200, в ответе version и team" 2>&1 | tee ai/traces/run-p6-01.log
   echo ${PIPESTATUS[0]}
   ```

   Это задача запуска 1 практики 5 для своего бэкенда. Подставьте свою задачу из [шага 3.2 практики 5](practice-5.md#шаг-32-запуск-1-30-мин-вместе-с-перерывом); «Заметки» — `"Нужен тест: POST /notes отвечает 201, в ответе id и title"`: в «Заметках» нет `/version`, и запуск закончится `not_found`, не проверив `linter_result`. PowerShell — как в том же шаге 3.2 практики 5, лог `ai\traces\run-p6-01.log`.

   Исход зависит от того, что модель напишет в `linter_result`, и меняется от запуска к запуску — на любом бэкенде. Поле «замечаний нет», а в файле теста ruff находит `I001` — строка `Отказ кода: linter_result «замечаний нет», а ruff нашёл I001 в generated/<файл>.` и код 1: проверка этого занятия сработала, это результат, а не поломка. Поле «замечаний осталось» — при правиле `SAYS_CLEAN` по умолчанию код 0. В ADR 006, раздел «Решение», строкой «Запуск с моделью»: исход (код и строка `Отказ…` или `Сбой…`, если есть), число вызовов LLM и минуты из строки `вызовов LLM: …`.

   Файл в `generated/` в ветку не идёт, только лог. Файл был в ветке — верните его: `git restore generated/<файл>`. Новый (`git status --short` показывает `?? generated/<файл>`) — удалите: `rm generated/<файл>` (PowerShell: `Remove-Item generated\<файл>`). Затем закоммитьте лог и ADR:

   ```bash
   git add ai/traces/run-p6-01.log docs/adr/006-reliability-and-mocks.md
   git commit -m "chore: add Crew run with model after reliability checks"
   git push
   ```

   **Если не получилось**

   - `Схема не получена, Crew не запущена: …` — стенд не поднят: [шаг 1.3 практики 5](practice-5.md#шаг-13-стенд-и-адрес-на-машине-crew-10-мин), затем повторите запуск. «Заметки», `No module named 'fastapi'` при старте `uvicorn` — шаг 2.7, «Если не получилось».
   - `Crew не уложилась в 900 с на задачу агента: результат не получен.` — модель на этой машине не успевает за лимит задачи. `ollama ps` должен показать строку с `qwen3:4b-instruct` (модель загружена); закройте лишние программы, загрузите модель заново по шагу 1.4 практики 5 и повторите один раз. Снова то же — это исход: запишите его в ADR 006 строкой «Запуск с моделью» (код 1, строка, минуты). `MAX_TASK_SECONDS` не меняйте.
   - `Сбой запуска: …` с советом `Локальная модель недоступна: …` — Ollama не запущена или `OLLAMA_BASE_URL` в `.env` неверен: `ollama list` должен ответить списком моделей.
3. **PR лучшего теста в бэкенд (20–30 мин).** Если на занятии практика 6 «Конфигурирования» ещё не прошла или не успели — шаг 4.1 дома, ссылка или причина в строке 7 раздела 4. CI бэкенда на Draft PR зелёный — переведите PR в Ready for review (кнопка на странице PR); дальше он идёт по обычным правилам бэкенда: обязательные проверки, ревью, сливают люди. На «Заметках» пункт пропустите.
4. **README помощника (10 мин).** Раздел «Тесты и CI»: две команды pytest и почему их две, что подменяют тесты Crew, как читать job и строку `TOTAL`, что делать при красном шаге.
5. **По желанию.** Автоматическое переключение провайдера с решением в ADR 006 и тестом на моках; guardrail задачи; вариант ReAct для остальных строк; «Заметки» — свои `SCHEMA` и `BACKEND_FILES` («Закончили раньше?» блока 2).

---

## Сводка ссылок

**Моки и тесты Crew**

- [Справка курса «Моки в курсе»](materials-6.md#справка-моки-в-курсе), [«Guardrail задачи в CrewAI»](materials-6.md#справка-guardrail-задачи-в-crewai), [«Повторы вызова модели в версии курса»](materials-6.md#справка-повторы-вызова-модели-в-версии-курса).
- [CrewAI: Custom LLM Implementation](https://docs.crewai.com/en/learn/custom-llm) — *Function Calling*, *Testing Your Custom LLM*. Сверяйте со справкой курса: страница описывает текущую версию CrewAI.
- [pytest: How to monkeypatch/mock modules and environments](https://docs.pytest.org/en/stable/how-to/monkeypatch.html) — *Monkeypatching functions*, *Monkeypatching environment variables*.
- [pytest-cov: Configuration](https://pytest-cov.readthedocs.io/en/latest/config.html) — `--cov-append`, `--cov-report`; столбцы отчёта и строка `TOTAL` — [coverage.py: Coverage summary](https://coverage.readthedocs.io/en/latest/commands/cmd_report.html).

**Повторы и таймауты**

- [OpenAI Python library](https://github.com/openai/openai-python) — разделы *Retries* и *Timeouts*: что повторяется по умолчанию, `max_retries` по умолчанию 2, таймаут по умолчанию 10 минут.

**CI**

- [GitHub Docs: Building and testing Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python) — *Caching Dependencies*, *Testing with pytest and pytest-cov*, *Using Ruff to lint and/or format code*.
- [GitHub Docs: Using workflow run logs](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs).
- [GitHub Docs: Managing GitHub Actions settings for a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository).
- [GitHub Docs: Pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests) — *Draft pull requests*.

**Каркасы курса и процесс**

- [`templates/pytest_llm_mock.py`](../templates/pytest_llm_mock.py), [`templates/guardrails_example.py`](../templates/guardrails_example.py), [`templates/retry_patterns.py`](../templates/retry_patterns.py), [`templates/ci-assistant.yml`](../templates/ci-assistant.yml), [`templates/test-coverage-report.md`](../templates/test-coverage-report.md).
- [Каркас `docs/reliability.md`](materials-6.md#каркас-docsreliabilitymd), [каркас ADR 006](materials-6.md#каркас-adr-006-помощника).
- [Conventional Commits (рус.)](https://www.conventionalcommits.org/ru/v1.0.0/), [Architectural Decision Records](https://adr.github.io/).

---

## История изменений

| Дата | Что изменено |
|---|---|
| 2026-11-15 | Первая версия: ветка `feature/reliability` (маршруты а, а′, б, б′, в, г, д), `pytest-cov` в `requirements.txt`; две пары: тесты Crew на фальшивой LLM с вызовом функций по разделу 2 `docs/reliability.md` (`tests_crew/`, своя команда pytest, сторож сети), проверка `linter_result` кодом в слоте `check_result` с двумя тестами курса, явные `max_retries` и `timeout` в `get_llm()`, совет человеку после `Сбой запуска` и одна строка при пустом ключе, два сбоя без модели; workflow `ci-assistant.yml` с lint и двумя шагами pytest, покрытие без порога; лучший тест в бэкенд — Draft PR или причина; ADR 006 «Принято» с результатом job; запуск с моделью — в домашнем задании |

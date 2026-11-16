"""Повторы и запасной путь вызовов LLM: решение курса и совет человеку по сбою.

Каркас практики 6. Копируется в репозиторий помощника:

    cp <клон курса>/templates/retry_patterns.py ai/llm_errors.py

Решение курса (docs/reliability.md, раздел 3; workshops/materials-6.md, справка «Повторы
вызова модели в версии курса»):

1. Повторы — явные max_retries и timeout в get_llm() (ai/llm_factory.py), значения — поля
   AISettings llm_max_retries и llm_timeout_s, задаются в .env:

       LLM(..., max_retries=settings.llm_max_retries, timeout=settings.llm_timeout_s)

   Имя параметра — max_retries: num_retries в crewai==1.15.22 уходит в запрос и ломает
   каждый вызов. Библиотека openai повторяет запрос max_retries раз (429, 5xx, обрыв,
   таймаут), агент CrewAI повторяет задачу ещё 2 раза (max_retry_limit по умолчанию, его
   не задавайте): до 3 x 3 = 9 запросов на один сбой.
2. Своего цикла повторов вокруг kickoff нет: попытки перемножатся, а каждый повтор
   запуска — 10–26 минут на CPU.
3. timeout подбирается вместе с MAX_TASK_SECONDS = 900 в ai/run_crew.py. Если
   3 x LLM_TIMEOUT_S не меньше MAX_TASK_SECONDS, зависший вызов кончается строкой
   «Crew не уложилась в 900 с на задачу агента: результат не получен.» через
   3 x LLM_TIMEOUT_S (300 с — около 15 минут). Меньше — до 9 запросов и «Сбой запуска:
   … Request timed out.» через около 9 x LLM_TIMEOUT_S (120 с — около 18 минут). Вызов на
   CPU идёт 1–2 минуты: таймаут меньше этого даёт ложные таймауты.
4. Запасной путь (минимум курса) — понятное сообщение, код возврата 1 и совет человеку.
   Строки run_and_check (ai/crew_result.py) не меняются: совет печатает main() в
   ai/run_crew.py после них — advice(exc, settings.llm_provider) из этого модуля. Ошибку
   ключа облака (RuntimeError из get_llm()) main() ловит вокруг build_crew() и печатает
   одной строкой.

Совет выбирается по тексту исключения kickoff и его причин и по провайдеру из .env
(LLM_PROVIDER): верхнее исключение — RuntimeError("Task execution failed: …"), в его тексте
уже есть «Request timed out», «Error code: 429» или «Connection error». К Ollama и к облаку
помощник ходит одним клиентом openai, поэтому тексты сбоев у них одни и те же, а совет —
разный. Л2 проверяется раньше Л1: начало у них общее. На другие сбои (например, 503 от
Ollama) совета нет — человек читает строку «Сбой запуска».

Начало каждой строки совета задаёт курс («Локальная модель недоступна:», «Облачный
провайдер недоступен:», «Модель не ответила», «Лимит облачного провайдера»): по нему
человек и проверка шага 2.7 находят совет. После начала — текст вашей команды из раздела 3
docs/reliability.md.

По выбору команды — автоматическое переключение провайдера: switch_target() ниже говорит,
куда переключаться. Только с решением в ADR 006, что уходит облачному провайдеру (задача,
схема, код и документация бэкенда, которые прочитали агенты), и с тестом на моках.

CrewAI здесь не импортируется: тесты этого модуля лежат в tests/.
"""

NO_OLLAMA = "Локальная модель недоступна: Ollama не отвечает по адресу из OLLAMA_BASE_URL. Запустите Ollama или задайте LLM_PROVIDER=cloud."
NO_CLOUD = "Облачный провайдер недоступен: нет ответа по адресу из CLOUD_BASE_URL. Проверьте сеть или задайте LLM_PROVIDER=ollama."
TIMEOUT = "Модель не ответила за отведённое время (LLM_TIMEOUT_S). Проверьте ollama ps, остановите лишнюю модель или стенд."
TIMEOUT_CLOUD = "Модель не ответила за отведённое время (LLM_TIMEOUT_S): облачный провайдер перегружен. Повторите позже или задайте LLM_PROVIDER=ollama."
RATE_LIMIT = "Лимит облачного провайдера исчерпан. Задайте LLM_PROVIDER=ollama или повторите позже."


def chain_text(exc: BaseException) -> str:
    """Классы и тексты исключения и его причин (__cause__, __context__) одной строкой."""
    parts: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        parts.append(f"{current.__class__.__name__}: {current}")
        current = current.__cause__ or current.__context__
    return " <- ".join(parts)


def advice(exc: BaseException, provider: str = "ollama") -> str | None:
    """Совет человеку по сбою вызова модели (Л1, Л2, Л5) или None; provider — LLM_PROVIDER."""
    text = chain_text(exc)
    cloud = provider == "cloud"
    if "Request timed out" in text:  # Л2: начало то же, что у Л1, — проверять первым
        return TIMEOUT_CLOUD if cloud else TIMEOUT
    if "Error code: 429" in text or "Rate limit" in text:  # Л5
        return RATE_LIMIT
    if "Connection error" in text:  # Л1; на облаке — нет сети или неверный CLOUD_BASE_URL
        return NO_CLOUD if cloud else NO_OLLAMA
    return None


def switch_target(exc: BaseException, provider: str, cloud_ready: bool) -> str | None:
    """По выбору команды: куда переключиться после сбоя, или None — не переключаться.

    Л1 на Ollama — на облако, если ключ и модель облака заданы (cloud_ready); Л5 и нет сети
    на облаке — на Ollama. Остальные сбои не переключают: таймаут (Л2) лечится не другим
    провайдером, а памятью машины. main() при не-None печатает, куда переключается, меняет
    settings.llm_provider, собирает Crew заново и запускает один раз — это не цикл повторов.
    """
    tip = advice(exc, provider)
    if provider == "ollama" and tip == NO_OLLAMA and cloud_ready:
        return "cloud"
    if provider == "cloud" and tip in (RATE_LIMIT, NO_CLOUD):
        return "ollama"
    return None

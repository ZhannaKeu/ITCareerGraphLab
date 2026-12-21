# Experiment 4 — аудит реализации и проверок

Дата отчёта: **2026-11-03**, Asia/Almaty. Приложение, серверы, Docker, браузер, localhost и browser automation не запускались. Commit/push/deploy не выполнялись.

## Итог аудита

[Предварительный аудит и формальные определения](experiment4.md) зафиксированы до реализации. Математическая M3 уже возвращала ID-топологический learning_order, но не weighted-ready curriculum и не результат симуляции уровней. Новый компонент явно помечен как Experiment 4; старый learning_order включён в результаты отдельно.

Closure, source/target unknown policy, Final v2 MAX, fallback=1 и формулы M1/M2/M3 сохранены. Уточнены только определения **нового** эксперимента: составная задача initial→final; applicable task-DAG; single-pass execution с блокировкой; отдельные planned/feasible coverage; сравнение последовательностей только одинаковых определений задач. Блокирующих противоречий, требующих изменения прежней методологии, не найдено.

## Изменения

- Python `research/sequences.py`: определения задач поверх compare, B1/B2/B3/M3-order, симуляция уровней, метрики и сходство.
- `services/experiment4.py`: pair/batch/protocol, версия и hashes, нормализованное хранение, экспорт; новая запись ExperimentRun kind=experiment4, без миграции и обновления старых записей.
- TypeScript `publication/experiment4.ts`: соответствующий браузерный протокол, Worker-адаптер и CSV/JSON.
- UI Research Experiments → Experiment 4: выбор профилей/G/τ/λ/unknown/weights, A/B и метода, 4-method table, три диаграммы, React Flow sequence с нарушениями и ghost-пререквизитами, task table, агрегаты/heatmap и экспорты.
- Тестовый build script и Pages workflow добавляют reference4; исходные research results не включаются в public data и не выдаются за новые вычисления.

## Автоматические проверки

| Проверка | Результат |
| --- | --- |
| `RUN_POSTGRES_TESTS=0 .venv/bin/python -m pytest backend/tests -q` | **121 passed, 5 skipped**, 113.08 s |
| Повтор `test_sequences.py test_experiment4.py` после финальной метаинформации | **18 passed**, 15.58 s |
| `PAGES_PARITY=1 npm test --prefix frontend` | **48 passed**, 15 test files |
| `npm run build --prefix frontend` | TypeScript и локальная production-сборка успешны |
| `npm run build:pages --prefix frontend` | TypeScript, Worker и Pages production-сборка успешны |
| `python3 scripts/check_pages.py` | Base, ресурсы, public bundle, SHA и allowlist проверены без HTTP |
| SHA 26 защищённых файлов данных/ядра/прежних сервисов | Без изменений |

Локальная среда Python 3.11.9 / Node 24.16.0. Целевой Python 3.12 не запускался в Docker; Pages workflow создаёт Python 3.12 references перед публикацией. Пять настоящих PostgreSQL-тестов намеренно пропущены. Остаётся прежнее предупреждение Starlette TestClient/httpx, не ошибка. Старые API-тесты используют внутрипроцессный TestClient с SQLite; новые endpoint-тесты вызывают функции напрямую, без HTTP-сервера.

### Математика и задачи

Проверены детерминированность и равные веса; parent→child; транзитивность, несколько родителей и общий parent без повторной оплаты; уже достигнутый τ; расширение 1→3, включая direct 1→2 + additional 2→3; explicit null и известный ноль; source scenarios 0/1/2; unknown target=4; циклы и некорректные уровни; полное/пустое покрытие и пустой знаменатель; разные определения задач с теми же ID; single/empty sequence correlation; отсутствие двойного учёта B.

Отдельные негативные тесты передают M3-порядку неполный набор задач и parent, который повышается только до 2 при τ=3: **симулятор возвращает нарушения**. Ноль не назначается по имени алгоритма. Для допустимого closed-набора каждый edge-level check действительно выполняется.

### Полный протокол и воспроизводимость

- 14 профилей, 182 направленные пары, G=51/14/50; 48 сценариев и 2184 структур; **69888 оценок планов**.
- Во всех 8736 pair/graph/τ/λ-клетках closed weighted_load сверена с отдельным вызовом неизменного backend run_experiment.M3. Это не только тест той же формулы внутри нового компонента.
- B3 и новый M3 совпадают по составу, длине, нагрузке и coverage; различие порядка не создаётся искусственно.
- Независимые пересчёты λ=0/.5/1/2 подтверждают неизменность задач/порядка и изменение только λB/load. λ=0 не удаляет prerequisites.
- Pair/batch совпадают для одной пары; replay локального run возвращает прежний payload. Предыдущий реально рассчитанный batch/pair остаётся равен по JSON; регрессии Experiments 1–3 проходят.
- Полные 48 сценариев, все последовательности/нарушения/метрики/сходство сверены Python↔TypeScript с atol=rtol=1e-10. Дополнительно шесть пар с обоими источниками/тремя unknown-сценариями и 18 синтетических проблем с уровнями/транзитивностью/пустыми наборами.

### Экспорты и UI

Проверены 69888 comparisons CSV, 384 summary CSV, 26208 similarity CSV, определения задач и полный JSON; run/data/config hashes, τ/λ, метод, unknown policy и версии. PublicSession dispatch и скачивание также проверены без сервера. UI-тест проверяет pinned version, выбранный τ, четыре метода, переключение Weight-first, реальные нарушенные связи и вызов экспорта.

Существующие SVG/PNG unit-тесты сохраняются: XML/provenance, пустые и одиночные данные, длинные подписи/несколько серий, PNG iTXt/pHYs/CRC. Настоящий Canvas, взаимодействие React Flow и печатный размер IEEE в браузере не проверены — это ручной этап пользователя.

### Исправления, обнаруженные проверками

При добавлении новых стилей допущена ошибка записи styles.css. Файл восстановлен из Git, а исходные production custom styles побайтово сопоставлены с сохранённым артефактом. Итоговый diff CSS содержит только новые правила Experiment 4; прежний интерфейс не был заменён минифицированной копией.

Одновременные большие E3/E4 экспорты сначала вызвали сильное замедление и тайм-ауты. E4 CSV переведён на последовательный проход по строкам без массива копий общей метаинформации; агрегаты вычисляются по одной клетке, без промежуточных 69888 metric-объектов. Тяжёлые test files выполняются последовательно. Набор сценариев и численные допуски не сокращались; после исправления вся frontend-регрессия проходит примерно за 19 секунд.

## Описательные наблюдения из изолированной проверки

Срез All / Final v2 MAX / source unknown=0 / λ=1, все 3 графа × 4 τ × 182 пары: 2184 плана на метод в каждом Comparison. Это результаты **заданного симулятора и предварительных данных**, не наблюдения об обучении людей и не автоматическое подтверждение H1–H4.

| Comparison | Метод | Условий нарушено | Планов с нарушениями | Среднее сценарное coverage |
| --- | --- | ---: | ---: | ---: |
| A | B1 | 3601 | 1219 | 0.897439 |
| A | B2 | 4163 | 1385 | 0.882953 |
| A | B3 | 0 | 0 | 1 |
| A | M3 sequence | 0 | 0 | 1 |
| B | B1 | 5139 | 1436 | 0.837537 |
| B | B2 | 5136 | 1465 | 0.840593 |
| B | B3 | 0 | 0 | 1 |
| B | M3 sequence | 0 | 0 | 1 |

B3/M3 имеют одинаковый порядок в 184 случаях, различный — в 2000, при одинаковых составе и нагрузке. Нельзя заключить, что M3 обучает лучше B3 или человека быстрее; алгоритмы здесь удовлетворяют формально заданным ограничениям. Неопределённые групповые требования исключены, coverage относится к разрешённым индивидуальным требованиям и допущениям.

## Перечень файлов

Новые:

- `backend/app/research/sequences.py`
- `backend/app/services/experiment4.py`
- `backend/tests/test_sequences.py`, `backend/tests/test_experiment4.py`
- `frontend/src/publication/experiment4.ts`
- `frontend/src/pages/Experiment4.tsx`
- `frontend/src/components/SequenceGraph.tsx`
- `frontend/tests/experiment4-parity.test.ts`
- `frontend/src/__tests__/Experiment4.test.tsx`
- `docs/experiment4.md`, `docs/experiment4-verification.md`

Дополнены: backend schemas/main; frontend api, Experiments, publication engine/session и styles; `scripts/prepare_pages.py`; Pages workflow; Vitest configuration и существующие API-mocks в App/PagesApp tests; README. Новые production-зависимости не устанавливались.

Не изменены исходные CSV, research/models.py, graph.py, classification JSON, прежние сервисы вычислений и reports, базовые TypeScript model/statistics. Новые reference4 — игнорируемые тестовые артефакты, не публикация и не замена старых экспериментов.

## Ручной этап и ограничения

[Полная инструкция и экспертные вопросы](experiment4.md#ручная-проверка). Запуск только пользователем: `docker compose up -d --build`. Для Pages — собственное решение пользователя о commit/push/deploy, автоматическая публикация агентом не выполнялась.

Проверить в браузере Pair/A/B/методы, parent initial≥τ и parent insufficient upgrade, CSV/JSON/PNG/SVG, 182-парный batch и 48-сценарный протокол, reload сохранённых локальных runs и исчезновение browser runs после перезагрузки. Убедиться, что прошлые Experiments 1–3 сохранены.

Требуют экспертной проверки: семантика рёбер и τ/min_level, корректность уровней профилей, групповые требования, калибровка весов и fallback, выбранная гранулярность задач и single-pass модель. Нет эмпирического исследования людей, времени, успешности или оптимальности обучения. Объём полного JSON/CSV может быть значительным, особенно на мобильных устройствах.

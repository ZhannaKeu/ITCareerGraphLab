# Experiment 1b — Double Counting of Skill Deficits under Prerequisite Graphs

> Входные данные предварительные (Unverified). Оценки — свойства модели, а не измерение фактической сложности перехода; выводы о превосходстве метода в реальных карьерных рекомендациях не делаются без независимой проверки.

## Параметры

- Протокол: `experiment1b-overlap-1.0.0`; реализация ядра: `1.1.0`; run ID: `3dd1a599f13f2816b6cd39bb8cfc78e9a7044d07bfef382d018fb8caef31c022`
- Графы: G1 (51 рёбер), G2 (14 рёбер), G3 (50 рёбер)
- τ: [1.0, 2.0, 3.0, 4.0]; λ: [0.5, 1.0, 2.0] (основное сравнение λ = 1)
- Профили: 14; переходов в сценарии: 182; сценариев: 36; строк: 6552
- Веса: `skill_weights_by_role_final_v2.csv`, MAX(weight_0_1) after canonical skill mapping; explicit unit fallback unchanged; Kahn (лексикографический); scope: all

## Определения методов

- **B0** — Existing M2: sum w*direct/4.
- **B1** — Naive: M2 + lambda * sum over transitive closure of w*unmet/4, unmet=max(0, tau-known); overlap with direct deficit not excluded.
- **B2** — Union: sum over direct U closure of w*max(direct, unmet)/4; independent of lambda.
- **M3** — Existing M3: M2 + lambda * sum w*max(0, unmet-direct)/4 (residual prerequisite burden).

## Версии входных данных и контрольные суммы

- Версия набора данных: `931ef23ff96179ef8aa9567604b6f13b292cb616b40f6131d726873ddfb30751`
- record_hash: `a010c4b6a6a5b74b314af30c2a5ba6cb0b9359d1d100f0303883d534fb81511c`
- source_data_hash: `93aef3e71b22478c828f34f98f465f2c3019c78999e291fdda52d8036fe7ca76`
- classification_hash: `bec5af891d945311e0d436807e821994948403d419ff8c683d0005b63eb2a1a6`
- G1: `3d73519dc7e88e32bb14cd388be6b54c2389bc3bacd6ca04278b12131dd1b67a`
- G2: `ce805b73d6493d030f81dd76117b9da33e944954d921b11447af1e45dfb8b762`
- G3: `cc22ff08483abbcc12fb962ecfdf4aa884b164ceb8a96c5f64fbe334fe83f9e8`
- Среда: Python 3.11.9, networkx 3.6.1, numpy 2.4.6

| Входной файл | SHA-256 |
|---|---|
| `backend/app/research/prerequisite_relations_v2.json` | `9f3d2407edbb32f3db77eb22af39bd4291ff0c5a77b413ffcb205e9a2a15862f` |
| `datasets/course_skills.csv` | `8206a8a376756c6f08890968015bee31177abbc95195613964ffca7b1139138c` |
| `datasets/demo/course_skills.csv` | `74529adeacb6732a426e9cda92fbf38649a8bc5fba44ddc846f2e8bc813b15c0` |
| `datasets/demo/prerequisites.csv` | `114424146b5c3a472db5f033756b0a9c91bea0cb93be27c5af8fae75689c0c2e` |
| `datasets/demo/role_requirements.csv` | `9a553044cf5673be259cda0c6db62b74761cfb72f79da9a142d9d6f86dac0a23` |
| `datasets/demo/role_skill_weights.csv` | `6c9e1727556f5debb79cc99efe37c0d4249e6af11483ed9641ea5ad3463f2176` |
| `datasets/demo/skill_dependents.csv` | `af9034d0050cb0949b0e75487755abcd2a016653e5a216ab994e6258becb4eb6` |
| `datasets/demo/skill_groups.csv` | `ff6aea1c6d6f2c58556fb56635c6148cb691fb05f0bf6416ddebeaac963c864f` |
| `datasets/demo/skill_levels.csv` | `d7874ab5e2dec7e5d6c3f7fd5494c88cdab360b43eb409dfc6317fca51cc3c41` |
| `datasets/demo/skill_mapping.csv` | `6a2dadb14787338d1ddb26be958b9f8242ad0f87c8985eb56371d118b9e705b6` |
| `datasets/demo/skill_weights_by_role_final_v2.csv` | `92827ba5b8dba734ac3a7ccfd9bb5c5b5e17b981c9d3f56e3eb551823c32120f` |
| `datasets/demo/skills.csv` | `5a0576e0b393371714817c03ed9cbd8f63958f092b966af262ac0aa0876e8af5` |
| `datasets/prerequisite_relations_v2.json` | `9f3d2407edbb32f3db77eb22af39bd4291ff0c5a77b413ffcb205e9a2a15862f` |
| `datasets/prerequisites.csv` | `e4877d587f7d44f8b8e9ae9d692b509cda0f989e1d94482ec32509e2d3278540` |
| `datasets/role_requirements.csv` | `3e55d2e330dc5a63c4d6b2cbe44bcf80882ce356ef325cc298183b76b2dd3827` |
| `datasets/role_skill_weights.csv` | `f5fa4a63b0557b54508384e6dcbb8caf154a8833cc56477e81daab99e76e4812` |
| `datasets/skill_dependents.csv` | `9ea1549b81c124171c308bd5142242af496ace558b9717d60a03a5d914f447e5` |
| `datasets/skill_groups.csv` | `d23b3e94501c69e11a34ca34f5d7bfb69b487a7029f2598862b0783739b70193` |
| `datasets/skill_levels.csv` | `af8df77ebf939c487ceee03beef8a554b9af1fdb4e9230cdd32e7a920d39edc3` |
| `datasets/skill_mapping.csv` | `75048fe10271165ec39912ec73d954acdcddcdef94b593cf158c683340abb5d3` |
| `datasets/skill_weights_by_role_final_v2.csv` | `0bf1cb66cea8ba0a46aaefc2442d6d71870e5b6d272bb995c183d3f99c1cca92` |
| `datasets/skills.csv` | `e0932d7b384c4bac58f956508dcb68c63633f13c395516c6a6d19366b5850a2d` |

Входные файлы до и после расчёта совпали побайтно.

| Выходной файл | SHA-256 |
|---|---|
| `experiment1b-summary.csv` | `35fbd1b5213e02eecae0e01cd59fa11ab61bf376568529beabd73c42c008a13c` |
| `experiment1b-transitions.csv` | `6cf5c70723f9766c4843aecb3875a51481bdf531b4de7b95520501fe0bc55d46` |

Хеш самого отчёта и полный перечень приведены в `experiment1b-manifest.json`.

## Результаты тестирования

### Проверки инвариантов на всех 6552 строках (допуск 1e-12)

| Инвариант | Нарушений |
|---|---|
| `B1_ge_M3` | 0 |
| `B2_eq_M3_at_lambda_1` | 0 |
| `B1_eq_B2_without_overlap_at_lambda_1` | 0 |
| `B1_minus_M3_eq_lambda_times_overlap` | 0 |
| `M3_ge_B0` | 0 |
| `zero_direct_gives_zero_scores` | 0 |

Все инварианты выполнены.

### Автотесты pytest: 41 тестов, ошибок 0, пропущено 0

| Тест | Статус |
|---|---|
| `test_b1_never_below_m3[1.0-0.0]` | passed |
| `test_b1_never_below_m3[1.0-0.5]` | passed |
| `test_b1_never_below_m3[1.0-1.0]` | passed |
| `test_b1_never_below_m3[1.0-2.0]` | passed |
| `test_b1_never_below_m3[1.0-10.0]` | passed |
| `test_b1_never_below_m3[2.0-0.0]` | passed |
| `test_b1_never_below_m3[2.0-0.5]` | passed |
| `test_b1_never_below_m3[2.0-1.0]` | passed |
| `test_b1_never_below_m3[2.0-2.0]` | passed |
| `test_b1_never_below_m3[2.0-10.0]` | passed |
| `test_b1_never_below_m3[3.0-0.0]` | passed |
| `test_b1_never_below_m3[3.0-0.5]` | passed |
| `test_b1_never_below_m3[3.0-1.0]` | passed |
| `test_b1_never_below_m3[3.0-2.0]` | passed |
| `test_b1_never_below_m3[3.0-10.0]` | passed |
| `test_b1_never_below_m3[4.0-0.0]` | passed |
| `test_b1_never_below_m3[4.0-0.5]` | passed |
| `test_b1_never_below_m3[4.0-1.0]` | passed |
| `test_b1_never_below_m3[4.0-2.0]` | passed |
| `test_b1_never_below_m3[4.0-10.0]` | passed |
| `test_b2_equals_m3_at_lambda_one[1.0]` | passed |
| `test_b2_equals_m3_at_lambda_one[2.0]` | passed |
| `test_b2_equals_m3_at_lambda_one[3.0]` | passed |
| `test_b2_equals_m3_at_lambda_one[4.0]` | passed |
| `test_overlap_counted_twice_only_by_b1` | passed |
| `test_b1_equals_b2_without_overlap[0.0]` | passed |
| `test_b1_equals_b2_without_overlap[0.5]` | passed |
| `test_b1_equals_b2_without_overlap[1.0]` | passed |
| `test_b1_equals_b2_without_overlap[2.0]` | passed |
| `test_b1_equals_b2_without_overlap[10.0]` | passed |
| `test_shared_transitive_prerequisite_counted_once` | passed |
| `test_unknown_source_level_uses_core_lower_bound` | passed |
| `test_zero_deficits_give_zero_scores[0.0]` | passed |
| `test_zero_deficits_give_zero_scores[0.5]` | passed |
| `test_zero_deficits_give_zero_scores[1.0]` | passed |
| `test_zero_deficits_give_zero_scores[2.0]` | passed |
| `test_zero_deficits_give_zero_scores[10.0]` | passed |
| `test_core_mismatch_is_reported_not_corrected` | passed |
| `test_ranking_deterministic_with_equal_scores` | passed |
| `test_reduced_real_scenario_invariants` | passed |
| `test_reduced_exports` | passed |

## Итоговая сравнительная таблица (λ = 1)

| G | τ | B0 | B1 | B2 | M3 | ср. B1−B2 | макс. B1−B2 | переходов B1−B2>0 | Spearman B1–M3 | Top-3 | Top-5 | ΔTop-3 | ΔTop-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 1 | 3.1143 | 3.7147 | 3.2254 | 3.2254 | 0.4892 | 1.5000 | 145 | 0.9823 | 0.929 | 0.986 | 3 | 1 |
| G1 | 2 | 3.1143 | 4.3923 | 3.3956 | 3.3956 | 0.9966 | 3.1411 | 152 | 0.9623 | 0.929 | 0.914 | 3 | 6 |
| G1 | 3 | 3.1143 | 5.2015 | 3.8330 | 3.8330 | 1.3685 | 4.1783 | 158 | 0.9490 | 0.905 | 0.886 | 4 | 7 |
| G1 | 4 | 3.1143 | 6.0595 | 4.5990 | 4.5990 | 1.4605 | 4.1783 | 162 | 0.9655 | 0.929 | 0.914 | 3 | 6 |
| G2 | 1 | 3.1143 | 3.1966 | 3.1298 | 3.1298 | 0.0668 | 0.2500 | 60 | 0.9941 | 1.000 | 0.986 | 0 | 1 |
| G2 | 2 | 3.1143 | 3.2803 | 3.1453 | 3.1453 | 0.1351 | 0.5000 | 62 | 0.9847 | 1.000 | 0.957 | 0 | 3 |
| G2 | 3 | 3.1143 | 3.3657 | 3.1608 | 3.1608 | 0.2049 | 0.7500 | 64 | 0.9768 | 1.000 | 0.929 | 0 | 5 |
| G2 | 4 | 3.1143 | 3.4581 | 3.2124 | 3.2124 | 0.2457 | 1.0000 | 69 | 0.9768 | 0.952 | 0.929 | 2 | 4 |
| G3 | 1 | 3.1143 | 3.6672 | 3.2254 | 3.2254 | 0.4418 | 1.5000 | 145 | 0.9788 | 0.929 | 0.943 | 3 | 3 |
| G3 | 2 | 3.1143 | 4.2973 | 3.3956 | 3.3956 | 0.9017 | 3.1411 | 152 | 0.9517 | 0.929 | 0.914 | 3 | 6 |
| G3 | 3 | 3.1143 | 5.0555 | 3.8217 | 3.8217 | 1.2338 | 4.1783 | 157 | 0.9403 | 0.881 | 0.871 | 5 | 8 |
| G3 | 4 | 3.1143 | 5.8565 | 4.5468 | 4.5468 | 1.3097 | 4.1783 | 160 | 0.9592 | 0.881 | 0.900 | 5 | 7 |

ΔTop-K — число исходных профилей (из 14), у которых меняется состав Top-K при замене B1 на M3. Top-3/Top-5 — средняя доля совпадения.

## Дополнительный анализ: λ = 0,5 и λ = 2

При λ ≠ 1 M3 = M2 + λ·(остаточная нагрузка) уже **не** является объединённой потребностью в уровнях навыков, поэтому равенство B2 = M3 не ожидается, а B1 − B2 не трактуется как избыточное начисление. Сопоставляется B1 − M3 = λ · Σ w·min(direct, unmet)/4.

| G | τ | λ | B0 | B1 | B2 | M3 | ср. B1−M3 | Spearman B1–M3 | Top-3 | Top-5 | ΔTop-3 | ΔTop-5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 1 | 0.5 | 3.1143 | 3.4145 | 3.2254 | 3.1699 | 0.2446 | 0.9914 | 0.952 | 0.986 | 2 | 1 |
| G1 | 1 | 2.0 | 3.1143 | 4.3150 | 3.2254 | 3.3366 | 0.9785 | 0.9560 | 0.929 | 0.886 | 3 | 7 |
| G1 | 2 | 0.5 | 3.1143 | 3.7533 | 3.3956 | 3.2550 | 0.4983 | 0.9827 | 0.952 | 0.986 | 2 | 1 |
| G1 | 2 | 2.0 | 3.1143 | 5.6702 | 3.3956 | 3.6770 | 1.9932 | 0.9058 | 0.905 | 0.886 | 4 | 8 |
| G1 | 3 | 0.5 | 3.1143 | 4.1579 | 3.8330 | 3.4737 | 0.6842 | 0.9784 | 0.952 | 0.914 | 2 | 6 |
| G1 | 3 | 2.0 | 3.1143 | 7.2888 | 3.8330 | 4.5518 | 2.7370 | 0.9019 | 0.810 | 0.886 | 8 | 7 |
| G1 | 4 | 0.5 | 3.1143 | 4.5869 | 4.5990 | 3.8566 | 0.7303 | 0.9867 | 0.905 | 0.929 | 4 | 5 |
| G1 | 4 | 2.0 | 3.1143 | 9.0047 | 4.5990 | 6.0837 | 2.9210 | 0.9564 | 0.952 | 0.914 | 2 | 6 |
| G2 | 1 | 0.5 | 3.1143 | 3.1554 | 3.1298 | 3.1220 | 0.0334 | 0.9980 | 1.000 | 1.000 | 0 | 0 |
| G2 | 1 | 2.0 | 3.1143 | 3.2788 | 3.1298 | 3.1453 | 0.1335 | 0.9847 | 1.000 | 0.957 | 0 | 3 |
| G2 | 2 | 0.5 | 3.1143 | 3.1973 | 3.1453 | 3.1298 | 0.0675 | 0.9941 | 1.000 | 0.986 | 0 | 1 |
| G2 | 2 | 2.0 | 3.1143 | 3.4464 | 3.1453 | 3.1763 | 0.2701 | 0.9706 | 0.952 | 0.914 | 2 | 5 |
| G2 | 3 | 0.5 | 3.1143 | 3.2400 | 3.1608 | 3.1375 | 0.1024 | 0.9906 | 1.000 | 0.957 | 0 | 3 |
| G2 | 3 | 2.0 | 3.1143 | 3.6170 | 3.1608 | 3.2073 | 0.4098 | 0.9533 | 0.929 | 0.886 | 3 | 7 |
| G2 | 4 | 0.5 | 3.1143 | 3.2862 | 3.2124 | 3.1633 | 0.1229 | 0.9874 | 1.000 | 0.957 | 0 | 3 |
| G2 | 4 | 2.0 | 3.1143 | 3.8019 | 3.2124 | 3.3105 | 0.4914 | 0.9451 | 0.905 | 0.886 | 4 | 5 |
| G3 | 1 | 0.5 | 3.1143 | 3.3908 | 3.2254 | 3.1699 | 0.2209 | 0.9902 | 0.952 | 0.957 | 2 | 3 |
| G3 | 1 | 2.0 | 3.1143 | 4.2201 | 3.2254 | 3.3366 | 0.8836 | 0.9490 | 0.905 | 0.900 | 4 | 7 |
| G3 | 2 | 0.5 | 3.1143 | 3.7058 | 3.3956 | 3.2550 | 0.4509 | 0.9776 | 0.952 | 0.957 | 2 | 3 |
| G3 | 2 | 2.0 | 3.1143 | 5.4804 | 3.3956 | 3.6770 | 1.8034 | 0.8838 | 0.905 | 0.843 | 4 | 10 |
| G3 | 3 | 0.5 | 3.1143 | 4.0849 | 3.8217 | 3.4680 | 0.6169 | 0.9796 | 0.952 | 0.986 | 2 | 1 |
| G3 | 3 | 2.0 | 3.1143 | 6.9968 | 3.8217 | 4.5292 | 2.4676 | 0.8885 | 0.810 | 0.886 | 8 | 7 |
| G3 | 4 | 0.5 | 3.1143 | 4.4854 | 4.5468 | 3.8305 | 0.6548 | 0.9831 | 0.905 | 0.971 | 4 | 2 |
| G3 | 4 | 2.0 | 3.1143 | 8.5986 | 4.5468 | 5.9793 | 2.6193 | 0.9435 | 0.857 | 0.929 | 6 | 5 |

## Интерпретация

1. При λ = 1 равенство B2 = M3 выполнено во всех переходах: M3 совпадает с объединённой потребностью в уровнях навыков.
2. Наивный метод B1 начисляет перекрывающиеся единицы дважды. Число переходов с B1 − B2 > 0: 60–162 из 182 в зависимости от конфигурации; максимальная разность 4.1783 достигается в конфигурациях: G1 τ = 3, G1 τ = 4, G3 τ = 3, G3 τ = 4.
3. Средний Spearman между ранжированиями B1 и M3 по исходным профилям — от 0.9403 до 0.9941; состав Top-3 меняется у 0–5, Top-5 — у 1–8 из 14 исходных профилей.
4. Разница между B1 и M3 — это формальное свойство способа агрегации: B1 − M3 = λ·Σ w·min(direct, unmet)/4. Она показывает, насколько ранжирование чувствительно к повторному учёту, но не свидетельствует о том, какой метод лучше предсказывает реальную сложность перехода.
5. Входные требования, веса и prerequisites предварительные (Unverified). Вывод о превосходстве M3 в реальных карьерных рекомендациях требует независимой экспертной или эмпирической проверки.

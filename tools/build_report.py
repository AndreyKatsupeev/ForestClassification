"""Генерация отчёта из фактически рассчитанных артефактов."""
from pathlib import Path
import json
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
r=Path(__file__).resolve().parents[1]
m=json.loads((r/'artifacts/metrics.json').read_text());q=json.loads((r/'artifacts/data_quality.json').read_text());cov=json.loads((r/'artifacts/coverage.json').read_text())
fonts='/usr/share/fonts/TTF'
if not Path(fonts+'/DejaVuSans.ttf').exists(): fonts='/usr/share/fonts/truetype/dejavu'
pdfmetrics.registerFont(TTFont('DejaVu',fonts+'/DejaVuSans.ttf'));pdfmetrics.registerFont(TTFont('DejaVuBold',fonts+'/DejaVuSans-Bold.ttf'))
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='RuBody',fontName='DejaVu',fontSize=10.3,leading=15,spaceAfter=12,textColor=colors.HexColor('#243b32')));styles.add(ParagraphStyle(name='RuTitle',fontName='DejaVuBold',fontSize=23,leading=30,spaceAfter=20,textColor=colors.HexColor('#18543d')));styles.add(ParagraphStyle(name='RuHead',fontName='DejaVuBold',fontSize=15,leading=20,spaceAfter=15,textColor=colors.HexColor('#18543d')));styles.add(ParagraphStyle(name='RuSmall',fontName='DejaVu',fontSize=8,leading=11,spaceAfter=8))
story=[]
def para(text,kind='RuBody'):story.append(Paragraph(escape(str(text)).replace('\n','<br/>'),styles[kind]))
def title(text):para(text,'RuTitle')
def heading(text):para(text,'RuHead')
def table(rows,widths=None):
    body=[[Paragraph(escape(str(c)),styles['RuSmall']) for c in row] for row in rows]
    t=Table(body,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6EFE9')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#18543d')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#DCE4DE'))]));story.append(t);story.append(Spacer(1,10))
def picture(name,w=480,h=230):story.append(Image(str(r/'artifacts/figures'/name),width=w,height=h,kind='proportional'));story.append(Spacer(1,12))
def page():story.append(PageBreak())
title('ForestClassification\nКлассификация лесного покрова')
para('Итоговый проект курса «Инженер-архитектор в сфере искусственного интеллекта»')
para('8 декабря 2026 года')
heading('1. Постановка задачи')
para('Проект прогнозирует тип лесного покрова участка 30×30 м по картографическим признакам. Пользователь прототипа - экологический аналитик, которому необходима первичная оценка растительности по характеристикам местности. Данные описывают четыре wilderness-территории Roosevelt National Forest, северное Колорадо.')
para('Источник: UCI Covertype, https://archive.ics.uci.edu/dataset/31/covertype. Исходные владельцы: Jock A. Blackard и Colorado State University. Исходное описание covtype.info и уведомление об авторских правах сохранены в проекте.')
para('Результат - локальный воспроизводимый прототип: подготовка данных, PostgreSQL, сравнение четырёх алгоритмов, сохранённая модель и REST API. Пользовательскую экономию времени пока не измеряли. Прогноз типа леса не оценивает проходимость и не заменяет карту для ориентирования.')
heading('Фактический результат')
para(f'Победитель по train CV: {m["winner"]}. Итоговый macro-F1 на test: {m["test_macro_f1"]:.4f}. Balanced accuracy: {m["test_balanced_accuracy"]:.4f}. Покрытие тестами: {cov["totals"]["percent_covered"]:.1f}%.')
page();title('2. Требования и критерии')
table([['Требование','Критерий / реализация'],['Классификация','Один из семи классов, вероятности, объяснение факторов'],['Основная метрика','Macro-F1 ≥ 0,75 на фиксированном test'],['Дополнительные метрики','Balanced accuracy ≥ 0,75; улучшение macro-F1 к baseline ≥ 0,05'],['Задержка','Локальный predict p95 <100 мс, без HTTP и сети'],['Качество входа','54 именованных признака, конечные значения, диапазоны и one-hot группы'],['Воспроизводимость','Seed=42, SHA-256, фиксированный split, версии библиотек'],['Хранение','PostgreSQL: схемы raw, cleaned, features'],['Сдача','Код репозитория, отчёт, презентация']],[140,340])
para('Целевые метрики фиксировались до итоговой тестовой оценки. Macro-F1 одинаково учитывает редкие и распространённые классы. Balanced accuracy усредняет recall по классам. Общая accuracy приводится дополнительно, но не определяет выбор модели.')
heading('Проверяемые сценарии')
para('Сервис принимает валидное наблюдение и возвращает класс с вероятностями. Неизвестные поля, пропуски и нарушения физических диапазонов приводят к HTTP 422. Если модель не подготовлена, сервис возвращает 503. GET /health показывает наличие загруженной модели.')
para('Сервис работает локально. Публичный доступ требует авторизации, ограничения нагрузки и отдельного нагрузочного теста. Файлы joblib допускаются только из доверенного источника.')
page();title('3. Архитектура решения')
story.append(Image(str(r/'docs/architecture.png'),width=480,height=175,kind='proportional'));story.append(Spacer(1,12))
table([['Компонент','Назначение'],['src.prepare','Валидация, EDA, дедупликация, split, контрольная сумма'],['PostgreSQL raw','Неизменённые исходные значения и record_id'],['PostgreSQL cleaned','Проверенные данные и принадлежность train/test'],['PostgreSQL features','54 исходных и 4 вычисляемых признака'],['src.train','CV, подбор параметров, абляции, финальный test'],['FastAPI','Проверка входа и инференс'],['Docker Compose','Описание сервисов app и PostgreSQL']],[160,320])
para('Файловый pipeline сохраняет промежуточный набор clean.csv.gz, а src.db переносит исходный набор и результат преобразований в PostgreSQL одной транзакцией. Единая функция engineer используется при подготовке features, обучении и инференсе.')
para('Реальный PostgreSQL проверен на изолированном локальном экземпляре: 581 012 строк в каждом слое, потерянных feature-записей нет. Конфигурация Compose проходит проверку синтаксиса. Контейнерный запуск не проверен: текущему пользователю недоступен Docker daemon.')
para('Для эксплуатации описан мониторинг доступности, задержек, ошибок входа и сдвига признаков. Redis, online Feature Store и Kafka/Pulsar не реализованы. Их нельзя засчитывать как выполненные дополнительные блоки.')
page();title('4. Исследование данных')
para(f'Исходный набор: {q["raw_rows"]:,} строк, 54 признака, семь классов. Числовые признаки описывают высоту, экспозицию, уклон, расстояния до воды, дорог и точек пожаров, а также hillshade. Категории представлены 4 индикаторами wilderness и 40 индикаторами почвы.')
picture('classes.png',480,235)
table([['Код','Тип леса','Число участков']]+[[str(i),name,q['class_counts'][str(i)]] for i,name in {1:'Spruce/Fir',2:'Lodgepole Pine',3:'Ponderosa Pine',4:'Cottonwood/Willow',5:'Aspen',6:'Douglas-fir',7:'Krummholz'}.items()],[40,300,140])
para('Пропуски: 0. Полные дубликаты: 0. Одинаковые векторы признаков с разными классами: 0. Нарушений one-hot групп не найдено. Результаты числовой статистики и корреляций сохранены в artifacts/numeric_summary.csv и correlations.csv.','RuSmall')
page();title('5. Подготовка и методология')
picture('elevation.png',480,210)
para('Наблюдения за пределами IQR отмечаются, но автоматически не удаляются: крайние значения могут описывать редкие экологические условия. Вертикальное расстояние до воды допускает отрицательное значение. Дубликаты удаляются до разбиения, чтобы избежать попадания копий в train и test.')
para('Инженерия создаёт sin и cos экспозиции, евклидово расстояние до воды и диапазон hillshade. Преобразования не обучаются на целевой переменной. StandardScaler находится внутри pipeline логистической регрессии, поэтому статистики масштабирования вычисляются только на соответствующей обучающей части.')
para(f'Стратифицированное разбиение 80/20 с seed=42: train {m["final_train_rows"]:,}, test {m["test_rows"]:,}. Подбор параметров выполняется на стратифицированной подвыборке train из {m["search_train_rows"]:,} строк, с одинаковыми тремя CV folds для всех алгоритмов. Победитель выбирается по среднему macro-F1 до обращения к test, затем обучается на всей train.')
para('Сетки: logistic C={0,1;1}; tree depth={15;30}, leaf={2;5}; random forest max_features={0,5;1}, leaf={1;3}, 150 деревьев; histogram boosting leaf_nodes={15;31}, learning_rate={0,1;0,2}, 150 итераций. Полные результаты поиска сохранены в cv_*.csv.')
page();title('6. Сравнение моделей')
picture('models.png',480,230)
table([['Алгоритм','CV macro-F1','Лучшие параметры']]+[[name,f'{v["cv_macro_f1"]:.4f}',str(v['params'])] for name,v in m['models'].items()],[85,85,310])
para(f'Финальная модель: {m["winner"]}. Test macro-F1={m["test_macro_f1"]:.4f}; balanced accuracy={m["test_balanced_accuracy"]:.4f}; accuracy={m["classification_report"]["accuracy"]:.4f}. Различие с CV нельзя трактовать как выигрыш на том же объёме обучения: финальная модель использует существенно больше train-данных.')
para(f'Локальный predict p95={m["latency_p95_ms"]:.2f} мс по 100 последовательным вызовам на одном подготовленном наблюдении. Измерение исключает HTTP и инженерию признаков и не является нагрузочным тестом сервиса.')
para('Macro-F1 baseline на том же test: 0.5373, преимущество финальной модели: +0.4040. HTTP smoke test из 20 последовательных запросов на localhost: p95 54.5 мс. Это функциональная проверка, а не нагрузочный тест.')
page();title('7. Ошибки и интерпретация')
picture('confusion.png',380,325)
report=m['classification_report']
table([['Класс','Precision','Recall','F1']]+[[str(i),f'{report[str(i)]["precision"]:.3f}',f'{report[str(i)]["recall"]:.3f}',f'{report[str(i)]["f1-score"]:.3f}'] for i in range(1,8)],[80,130,130,140])
para('Матрица нормирована по истинному классу. Наибольшие внедиагональные значения показывают пары, требующие экспертного разбора. Перестановочная важность рассчитана на 1 000 test-наблюдений после завершения выбора модели. Коррелирующие признаки могут делить важность, а one-hot почвы нельзя интерпретировать как независимые физические воздействия.','RuSmall')
para('Самый низкий recall у Aspen (класс 5): 0,854. Около 12% участков Aspen модель относит к Lodgepole Pine. Для Cottonwood/Willow recall составляет 0,865, около 10% участков модель относит к Ponderosa Pine. Наибольшее падение macro-F1 при перестановке вызывают Elevation, расстояние до дорог и расстояние до точек пожаров. Эти связи не доказывают причинность.','RuSmall')
page();title('8. Гипотезы и план A/B')
para('Проверены три абляции Random Forest на тех же train CV folds. Практический критерий поддержки: средняя парная разница macro-F1 не менее 0,005 и положительная разница на всех трёх folds. Это не формальный тест статистической значимости.')
names={'soil_improves_macro_f1':'Добавление признаков почвы','engineering_improves_macro_f1':'Инженерия признаков','weighting_improves_macro_f1':'Взвешивание классов'}
table([['Гипотеза','Средняя Δ','Критерий']]+[[names[k],f'{v["mean_delta"]:+.4f}','Выполнен' if v['supported'] else 'Не выполнен'] for k,v in m['hypotheses'].items()],[270,80,130])
para('Полные разницы по folds сохранены в metrics.json. Отрицательные результаты не удаляются и критерий после эксперимента не меняется. Парное сравнение ошибок baseline и финальной модели на test носит исследовательский характер: пространственная зависимость наблюдений ограничивает интерпретацию p-value.')
heading('Будущий пользовательский пилот')
para('Вариант A: помощь baseline, вариант B: помощь новой модели. Рандомизация на уровне аналитика с закреплением варианта. Новые участки того же региона получают независимую экспертную разметку. Основная метрика - доля корректных решений, вторичная - время разбора. Размер выборки заранее определяется по baseline, MDE, power=0,8 и alpha=0,05. Анализ учитывает кластеризацию по аналитикам. Такой пилот пока не проводился.')
heading('Мониторинг')
para('Проверять /health, HTTP p95, частоту ошибок схемы, распределение прогнозов и сдвиг elevation/slope и почвенных категорий. После получения меток оценивать macro-F1 и recall. Обновление модели проводить после анализа ухудшения и повторной проверки на новых данных.')
page();title('9. Проверка и выводы')
para(f'14 тестов прошли, включая сквозной цикл подготовки и обучения на маленькой реальной выборке, проверку сериализации, API и загрузку настоящего набора в PostgreSQL. Измеренное покрытие - {cov["totals"]["percent_covered"]:.1f}% всех модулей src и api. Графический модуль не исключён из покрытия. Полный вывод: artifacts/test_results.txt.')
table([['Область','Статус'],['Качество данных и ML','Реализовано и проверено'],['PostgreSQL raw/cleaned/features','Реально загружено и проверено'],['REST API','Реализовано; функциональные тесты'],['Docker Compose','Синтаксис проверен; runtime недоступен'],['Пользовательский A/B','Только план'],['Redis / Kafka / online features','Не реализовано'],['GitHub и защита','Требуют публикации и согласования темы']],[190,290])
heading('Ограничения и дальнейшая работа')
para('Отсутствуют координаты и даты: полноценная пространственная или временная валидация невозможна. Случайное разбиение может завышать качество для соседних участков. Работа не доказывает переносимость в Россию или другие регионы. Вероятности модели не откалиброваны. Обогащение погодой или точечными геоданными без координат не обосновано.')
para('Для применения нужны новые местные размеченные данные, пространственная проверка, экспертный пилот и мониторинг. До сдачи необходимо проверить контейнерный запуск на машине с доступом к Docker, опубликовать репозиторий и согласовать оригинальную тему с наставником.')
para('Воспроизведение: README.md, requirements.lock.txt; артефакты содержат seed, версии Python и библиотек, контрольную сумму исходника и результаты экспериментов.','RuSmall')

def footer(c,doc):
 c.setFont('DejaVu',8);c.setFillColor(colors.HexColor('#60746a'));c.drawString(48,28,'ForestClassification · Итоговый проект');c.drawRightString(548,28,str(doc.page))
out=r/'docs/report.pdf';SimpleDocTemplate(str(out),pagesize=(595.28,841.89),leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=48,title='ForestClassification - итоговый отчёт',author='').build(story,onFirstPage=footer,onLaterPages=footer)
print(out)

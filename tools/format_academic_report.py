"""Формальное оформление отчёта, включение приложения и архитектурных схем."""
from copy import deepcopy
from pathlib import Path
import re
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

AUTHOR='Кацупеев Андрей Александрович'
SOURCE=Path('tools/templates/report_base.docx')
OUT=Path('docs/report.docx')


def run_style(run,size=14,bold=None):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.font.color.rgb=RGBColor(0,0,0)
    if bold is not None:run.bold=bold
    rpr=run._r.get_or_add_rPr();fonts=rpr.find(qn('w:rFonts'))
    if fonts is None:fonts=OxmlElement('w:rFonts');rpr.insert(0,fonts)
    for key in ('ascii','hAnsi','eastAsia','cs'):fonts.set(qn('w:'+key),'Times New Roman')
    for key in list(fonts.attrib):
        if 'Theme' in key:del fonts.attrib[key]


def configure(d):
    for style in d.styles:
        if not hasattr(style,'font'):continue
        style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
        for border in style.element.xpath('./w:pPr/w:pBdr'):border.getparent().remove(border)
    normal=d.styles['Normal'];normal.font.size=Pt(14)
    normal.paragraph_format.line_spacing=1.2
    normal.paragraph_format.first_line_indent=Cm(1.25)
    normal.paragraph_format.space_after=Pt(6)
    for name,size in [('Title',20),('Heading 1',16),('Heading 2',14),('Caption',12)]:
        st=d.styles[name];st.font.size=Pt(size);st.font.bold=name!='Caption'
        st.paragraph_format.first_line_indent=Cm(0);st.paragraph_format.line_spacing=1.15
        st.paragraph_format.space_before=Pt(10);st.paragraph_format.space_after=Pt(8)
        st.paragraph_format.keep_with_next=name!='Caption'
    d.styles['Caption'].paragraph_format.space_before=Pt(4)
    d.styles['Caption'].paragraph_format.space_after=Pt(4)
    for section in d.sections:
        section.page_width=Cm(21);section.page_height=Cm(29.7)
        section.left_margin=Cm(3);section.right_margin=Cm(1.5)
        section.top_margin=section.bottom_margin=Cm(2)
        section.header_distance=section.footer_distance=Cm(1)


def replace_text(p,text):
    p.text=text


def formal_text(text):
    for a,b in [('581,012','581 012'),('464,809','464 809'),('116,203','116 203'),('30,000','30 000'),
                ('0.9414','0,9414'),('0.9297','0,9297'),('0.9664','0,9664'),('0.5373','0,5373'),
                ('0.4040','0,4040'),('23.11','23,1'),('54.5','54,5'),('82.0%','84,3%'),('84.3%','84,3%')]:
        text=text.replace(a,b)
    text=text.replace('финальная модель: forest','финальная модель: Random Forest').replace('Финальная модель: forest','Финальная модель: Random Forest')
    return text


def main():
    d=Document(SOURCE);configure(d)
    paragraphs=list(d.paragraphs)
    # Исходные ручные разрывы заменяются началом глав с новой страницы.
    for p in list(d.paragraphs):
        if not p.text.strip() and not p._p.xpath('.//w:drawing'):
            p._p.getparent().remove(p._p)
    for p in d.paragraphs:
        if p.text.startswith('1. Постановка'):p.style='Heading 1'
        if p.style.name=='Heading 1':p.paragraph_format.page_break_before=True
        if p.text:replace_text(p,formal_text(p.text))
    # Удаляется прежняя укрупнённая картинка: две новые модели находятся в приложении Б.
    architecture_picture=paragraphs[17]
    if architecture_picture._p.getparent() is not None:architecture_picture._p.getparent().remove(architecture_picture._p)
    updates={
      6:'В результате разработан локальный воспроизводимый прототип, включающий подготовку данных, PostgreSQL, сравнение четырёх алгоритмов, сохранённую модель, REST API, Feature Store и потоковую обработку Kafka. Пользовательская экономия времени не измерялась. Прогноз типа леса не оценивает проходимость и не заменяет карту для ориентирования.',
      8:'По результатам кросс-валидации выбрана модель Random Forest. На тестовой выборке получены macro-F1 = 0,9414 и balanced accuracy = 0,9297. Пройдены 18 тестов; совокупное покрытие модулей src и api составило 84,3%.',
      19:'Работа PostgreSQL проверена на полном датасете: в каждом слое размещено 581 012 строк, потерянные записи отсутствуют. Docker-стенд PostgreSQL, Redis, Kafka, FastAPI и consumer запущен и проверен. В истории признаков и Redis размещено по 1000 объектов. Результаты представлены в artifacts/runtime_validation.json.',
      20:'Реализованы offline-хранилище истории, online-доступ через Redis, SQL backfill и передача событий через Kafka. Подробное описание приведено в приложении А. Контекстная модель IDEF0, её декомпозиция A0 и диаграмма потоков данных DFD приведены в приложении Б. Для эксплуатации предусмотрен план мониторинга доступности, задержек, ошибок входа и сдвига признаков.',
      54:'Пройдены 18 тестов, включая сквозной цикл подготовки и обучения на выборке реальных данных, проверку сериализации, REST API и загрузку полного датасета в PostgreSQL. После тестов и проверок CLI совокупное покрытие модулей src и api составило 84,3%. Графический модуль не исключался из расчёта. Дополнительно выполнены сквозные проверки реальных Kafka и Redis, включая повторную доставку и отказ online-хранилища.',
      57:'Для практического применения необходимы новые местные размеченные данные, пространственная проверка, экспертный пилот и мониторинг. Репозиторий подготовлен локально. Публикация в выбранном GitHub-аккаунте и согласование оригинальной темы выполняются отдельно.',
    }
    for index,text in updates.items():replace_text(paragraphs[index],text)
    # Строгое отделение титульного листа от основной части.
    first=d.paragraphs[0]
    for p in list(d.paragraphs)[:3]:p._p.getparent().remove(p._p)
    title_nodes=[]
    def cover(text,size=14,bold=False,align=WD_ALIGN_PARAGRAPH.CENTER,after=12):
        p=d.add_paragraph();p.alignment=align;p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_after=Pt(after)
        run_style(p.add_run(text),size,bold);title_nodes.append(p._p)
    cover('Итоговый проект курса\n«Инженер-архитектор в сфере\nискусственного интеллекта»',14,after=80)
    cover('КЛАССИФИКАЦИЯ ЛЕСНОГО ПОКРОВА\nПО РЕЛЬЕФУ И ПОЧВЕННЫМ ПРИЗНАКАМ',18,True,after=16)
    cover('Система ForestClassification на основе датасета Covertype',14,after=80)
    cover('Автор:\n'+AUTHOR,14,align=WD_ALIGN_PARAGRAPH.RIGHT,after=100)
    cover('2026',14,after=0)
    for element in reversed(title_nodes):d._element.body.insert(0,element)
    # Обновление прежних статусов и состава инфраструктуры в таблицах.
    for table in d.tables:
        for row in table.rows:
            for cell in row.cells:
                value=cell.text
                if value=='Описание сервисов app и PostgreSQL':cell.text='PostgreSQL, Redis, Kafka, FastAPI и consumer'
                elif value=='Синтаксис проверен; runtime недоступен':cell.text='Контейнерный запуск и взаимодействие сервисов проверены'
                elif value=='Не реализовано':cell.text='Реализовано; проверены история, материализация и доставка событий'
                else:
                    for p in cell.paragraphs:
                        if p.text:p.text=formal_text(p.text)
    t=d.tables[3]
    for row,algorithm,cv,params in [(1,'Логистическая регрессия','0,5361','C = 1'),(2,'Дерево решений','0,6718','max_depth = 30; min_samples_leaf = 2'),(3,'Случайный лес','0,7552','max_features = 0,5; min_samples_leaf = 1'),(4,'Градиентный бустинг','0,6893','learning_rate = 0,1; max_leaf_nodes = 31')]:
        for c,v in zip(t.rows[row].cells,[algorithm,cv,params]):c.text=v
    # Дополнение переносится в единый отчёт без служебных сообщений о редактировании.
    a=Document('docs/streaming_addendum.docx')
    p=d.add_paragraph('Приложение А. Feature Store и потоковая обработка',style='Heading 1');p.paragraph_format.page_break_before=True
    section_number=0;started=False;stop=False
    for p in a.paragraphs:
        text=p.text.strip()
        if not text:continue
        if text=='Kafka и Feature Store':continue
        if text.startswith('Дополнение к отчёту'):continue
        if text in ('Перед сдачей','Демонстрация на защите'):break
        if p.style.name in ('Title','Heading 1'):
            section_number+=1
            new=d.add_paragraph(f'А.{section_number}. {text}',style='Heading 2')
        else:
            style='List Number' if p.style.name=='List Number' else 'List Bullet' if p.style.name=='List Bullet' else 'Normal'
            new=d.add_paragraph(formal_text(text),style=style)
            if text.startswith('Источник справочника'):new.text='Источник справочника: UCI Covertype. https://archive.ics.uci.edu/dataset/31/covertype.'
            if text.startswith('Документация:'):new.text='Документация клиента Kafka: Confluent Kafka Python Client. https://docs.confluent.io/kafka-clients/python/current/overview.html.'
    # Две полноценные архитектурные модели на альбомных листах.
    section=d.add_section(WD_SECTION_START.NEW_PAGE)
    section.orientation=WD_ORIENT.LANDSCAPE;section.page_width=Cm(29.7);section.page_height=Cm(21)
    section.left_margin=section.right_margin=Cm(2);section.top_margin=section.bottom_margin=Cm(1.7)
    section.different_first_page_header_footer=False
    d.add_heading('Приложение Б. Архитектурные модели',level=1).paragraph_format.page_break_before=False
    p=d.add_paragraph('Б.1. Контекстная модель IDEF0',style='Heading 2')
    d.add_paragraph('Показана функция A0 с входами I1–I2, управляющими воздействиями C1–C2, выходами O1–O2 и механизмами M1–M4. Точка зрения — разработчик системы. Граница модели охватывает подготовку данных, обучение и предоставление прогноза.')
    p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0);p.add_run().add_picture('docs/figures/idef0.png',width=Cm(23.5))
    d.add_paragraph('Рисунок Б.1 — Контекстная диаграмма IDEF0 A-0 системы ForestClassification',style='Caption')
    d.add_paragraph('Источник: разработано автором по архитектуре проекта. Правила расположения ICOM-интерфейсов: NIST, FIPS PUB 183 (1993), раздел 3.3.2. https://nvlpubs.nist.gov/nistpubs/Legacy/FIPS/fipspub183.pdf.',style='Caption')
    p=d.add_paragraph('Б.2. Декомпозиция IDEF0 A0',style='Heading 2');p.paragraph_format.page_break_before=True
    d.add_paragraph('A0 декомпозирована на функции A1–A4: подготовка данных, обучение модели, сохранение и публикация признаков, предоставление прогноза. Граничные интерфейсы I1–I2, C1–C2, M1–M4 и O1–O2 согласованы с A-0. O2 включает модель, метрики и историю признаков.')
    p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0);p.add_run().add_picture('docs/figures/idef0_decomposition.png',width=Cm(23.5))
    d.add_paragraph('Рисунок Б.2 — Декомпозиция IDEF0 A0 на функции A1–A4',style='Caption')
    d.add_paragraph('Источник: разработано автором по архитектуре проекта. Механизмы наследуются из A-0; обученная модель поступает в A4 как управляющее воздействие. Историческое и online-хранение, Kafka и обработка событий объединены в A3. Пересечения без узлов не соединяют потоки.',style='Caption')
    p=d.add_paragraph('Б.3. Диаграмма потоков данных DFD',style='Heading 2');p.paragraph_format.page_break_before=True
    d.add_paragraph('Представлены процессы подготовки, обучения, backfill, публикации, обработки событий и получения прогноза. Хранилища обозначены открытыми блоками D1–D5, внешние сущности — прямоугольниками E1–E2. Запрос аналитика содержит 54 признака либо идентификатор объекта.')
    p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0);p.add_run().add_picture('docs/figures/dfd.png',width=Cm(23.5))
    d.add_paragraph('Рисунок Б.3 — DFD уровня 1: основные потоки данных системы ForestClassification',style='Caption')
    d.add_paragraph('Источник: разработано автором по src.db, src.feature_store, src.streaming и api.main. Справочник enrichment объединён со слоями PostgreSQL в D1; модель и метрики представлены в D2. Kafka используется как долговременный журнал событий, обозначенный D4.',style='Caption')
    # Согласованное оформление всех текстовых объектов.
    in_arch=False
    for p in d.paragraphs:
        if p.text.startswith('Приложение Б.'):in_arch=True
        role=p.style.name
        if p._p in title_nodes:continue
        if role=='Heading 1':size=16
        elif role=='Heading 2':size=14
        elif role=='Caption':size=11
        else:size=12 if in_arch else 14
        if role in ('Normal','List Number','List Bullet'):
            p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing=1.1 if in_arch else 1.2
            if in_arch:p.paragraph_format.first_line_indent=Cm(0)
            if role!='Normal':p.paragraph_format.first_line_indent=Cm(0)
        if p._p.xpath('.//w:drawing'):p.paragraph_format.line_spacing=1;p.paragraph_format.first_line_indent=Cm(0)
        for run in p.runs:run_style(run,size,role.startswith('Heading'))
    for i,table in enumerate(d.tables):
        table.autofit=False
        for ri,row in enumerate(table.rows):
            for cell in row.cells:
                cell.vertical_alignment=0
                tcpr=cell._tc.get_or_add_tcPr()
                for shading in list(tcpr.findall(qn('w:shd'))):tcpr.remove(shading)
                if ri==0:
                    shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F2F2F2');tcpr.append(shade)
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.1;p.paragraph_format.space_after=Pt(4)
                    p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                    for run in p.runs:run_style(run,11.5,ri==0)
            if ri==0:
                repeat=OxmlElement('w:tblHeader');row._tr.get_or_add_trPr().append(repeat)
        width=Cm(16.5)/len(table.columns)
        for col in table.columns:col.width=int(width)
        for row in table.rows:
            for cell in row.cells:cell.width=int(width)
    # Перераспределение ширины таблицы параметров.
    for row in d.tables[3].rows:
        for c,w in zip(row.cells,[4.2,2.5,9.8]):c.width=Cm(w)
    # Иллюстрации исходной части помещаются внутри полей A4.
    old_shapes=list(d.inline_shapes)[:-3]
    for shape in old_shapes:
        if shape.width>Cm(16.5):
            ratio=Cm(16.5)/shape.width;shape.height=int(shape.height*ratio);shape.width=Cm(16.5)
    matrix=old_shapes[-1]
    ratio=Cm(12)/matrix.width;matrix.height=int(matrix.height*ratio);matrix.width=Cm(12)
    # Номер страницы не печатается на титульном листе.
    d.sections[0].different_first_page_header_footer=True
    for section in d.sections:
        footer=section.footer
        p=footer.paragraphs[0];p.clear();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)
        p.paragraph_format.first_line_indent=Cm(0)
        for run in p.runs:run_style(run,11)
    d.core_properties.author=AUTHOR;d.core_properties.last_modified_by=AUTHOR
    d.core_properties.title='Классификация лесного покрова по рельефу и почвенным признакам'
    d.core_properties.subject='Итоговый проект ForestClassification'
    # Убираются цветовые темы: весь видимый текст Word — чёрный Times New Roman.
    for el in d._element.iter(qn('w:rPr')):
        col=el.find(qn('w:color'))
        if col is not None:
            col.attrib.clear();col.set(qn('w:val'),'000000')
    d.save(OUT)

if __name__=='__main__':main()

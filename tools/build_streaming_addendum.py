"""Редактируемое дополнение; основной report.docx не изменяется."""
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def main():
    result=json.loads(Path('artifacts/services_validation.json').read_text())
    coverage=json.loads(Path('artifacts/coverage.json').read_text())['totals']['percent_covered']
    assert result['status']=='passed'
    doc=Document()
    section=doc.sections[0]
    section.page_width=Inches(8.5);section.page_height=Inches(11)
    section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    for name in ['Normal','Title','Heading 1','Heading 2','List Number','List Bullet','Footer']:
        style=doc.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
        style.font.size=Pt(12)
        fonts=style.element.find(qn('w:rPr'))
        if fonts is not None:
            for f in fonts.findall(qn('w:rFonts')):
                for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
                    f.attrib.pop(qn('w:'+key),None)
        style.paragraph_format.line_spacing=1.1
        style.paragraph_format.space_after=Pt(6)
    doc.styles['Title'].font.size=Pt(18)
    doc.styles['Heading 1'].font.size=Pt(15)
    doc.styles['Heading 1'].paragraph_format.space_before=Pt(12)
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'),'nil')
    footer=section.footer.paragraphs[0]
    footer.add_run('ForestClassification · Дополнение от 14.12.2026'.replace(' · ',' — '))
    footer.add_run('    ');p=footer.add_run();field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._r.addnext(field)
    def para(text): doc.add_paragraph(text)
    def heading(text): doc.add_heading(text,level=1)
    def link(label,url):
        p=doc.add_paragraph();h=OxmlElement('w:hyperlink')
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
        r=OxmlElement('w:r');t=OxmlElement('w:t');t.text=label;r.append(t);h.append(r);p._p.append(h)
    doc.add_paragraph('Kafka и Feature Store',style='Title')
    para('Дополнение к отчёту итогового проекта ForestClassification. Реализованы хранение истории признаков, online-доступ через Redis, потоковая обработка Kafka и справочное обогащение с сайта UCI. Основной редактируемый отчёт сохранён без изменений.')
    heading('Признаки и историческая загрузка')
    para('Версия v1 содержит 54 исходных признака Covertype и четыре производных: Aspect_sin, Aspect_cos, Distance_To_Hydrology и Hillshade_range. Функция engineer едина для обучения и прогноза. Пять ключевых признаков также доступны как типизированные SQL-столбцы: высота, уклон, экспозиция и расстояния до воды и дорог. Целевая переменная Cover_Type и служебное разбиение train/test в online store не передаются.')
    para('PostgreSQL хранит feature_store.history с ключом record_id, feature_version и available_at. SQL-функция feature_store.backfill загружает историю из features.observations. При повторе с тем же временем строки не дублируются. Offline-запрос выбирает последнюю версию, доступную не позже заданного момента.')
    para('У исходного датасета нет дат наблюдений и координат. available_at — время доступности признаков в системе; его нельзя трактовать как дату обследования леса. Для демонстрации загружено 1000 объектов. Параметр limit позволяет выполнить backfill всего датасета.')
    heading('Online-доступ и внешнее обогащение')
    para('Redis использует ключи forest:features:v1:{record_id} и TTL 24 часа. Материализация восстанавливает кэш из PostgreSQL. API GET /features/{record_id} возвращает признаки, POST /predict/stored/{record_id} выполняет прогноз по сохранённому объекту. При отсутствии ключа возвращается 404, при недоступности Redis — 503.')
    para('BeautifulSoup извлекает из HTML UCI названия четырёх wilderness areas: Rawah, Neota, Comanche Peak и Cache la Poudre. Сохраняются URL, время загрузки, SHA-256 и снимок HTML. Названия присоединяются по one-hot-признаку территории и передаются как справочный контекст; модель их не использует. Рост качества от такого обогащения не заявляется.')
    link('Источник справочника: UCI Covertype','https://archive.ics.uci.edu/dataset/31/covertype')
    doc.add_page_break()
    doc.add_paragraph('Доставка и восстановление',style='Title')
    para('Producer воспроизводит поток статического датасета; живые датчики не подключены. Топик forest.features.v1 имеет три partitions. Ключ сообщения равен record_id. При неизменном числе partitions события одного объекта попадают в одну partition. Несколько consumers группы forest-online-v1 распределяют partitions между собой.')
    para('Producer включает idempotence и acks=all, проверяет результаты доставки и flush. UUID события детерминирован объектом, версией и временем. Повторная публикация одного состояния получает тот же UUID.')
    heading('Порядок обработки события')
    for text in [
        'Consumer проверяет схему, ключ, UUID и согласованность производных признаков.',
        'В одной транзакции PostgreSQL записывает историю и событие в feature_store.inbox.',
        'После commit БД обновляет Redis последней версией объекта из PostgreSQL.',
        'Только после успеха обеих записей синхронно подтверждает Kafka offset.'
    ]: doc.add_paragraph(text,style='List Number')
    para('Если Redis недоступен после commit PostgreSQL, offset остаётся неподтверждённым. При рестарте событие поступает снова: PostgreSQL дедуплицирует его, consumer восстанавливает Redis и подтверждает offset. Повторный UUID с другим содержимым считается ошибкой.')
    para('Атомарный Lua-скрипт не позволяет старой версии заменить новую в кэше. При одинаковом времени и разном содержимом фиксируется конфликт. После истечения TTL повтор старого сообщения также восстанавливает последнюю версию из PostgreSQL.')
    heading('Гарантии и границы стенда')
    para('Гарантия доставки — at-least-once с идемпотентной обработкой. Общей exactly-once транзакции Kafka, PostgreSQL и Redis нет. Некорректное сообщение останавливает consumer без подтверждения offset, чтобы избежать незаметной потери данных.')
    para('Docker Compose запускает PostgreSQL, Redis с AOF, Kafka в режиме KRaft, API, consumer и служебные init-контейнеры. Данные сохраняются в отдельных томах. Используются один broker и replication factor 1; это учебный стенд без резервирования. Для промышленной эксплуатации нужны ACL/TLS, мониторинг и согласованная обработка ошибочных сообщений.')
    link('Документация: Confluent Kafka Python client','https://docs.confluent.io/kafka-clients/python/current/overview.html')
    doc.add_page_break()
    doc.add_paragraph('Результаты проверки',style='Title')
    para('Проверки выполнены на реальных PostgreSQL, Redis и Kafka. Машиночитаемые результаты сохранены в artifacts/services_validation.json; инструкции запуска — в docs/streaming_and_feature_store.md.')
    for text in [
        'Внешняя страница UCI загружена; распознаны все четыре природные территории.',
        'Защита Redis от устаревших данных и offline-фильтр по времени прошли проверку.',
        'При отказе Redis Kafka offset не подтверждён; повтор обработан успешно.',
        f"Два consumers одной группы обработали {sum(w['messages'] for w in result['consumers'])} сообщений: 100 событий, опубликованных дважды.",
        f"Для проверяемых событий в inbox найдено {result['unique_events']} уникальных записей; повторы не увеличили историю.",
        'Результаты HTTP-прогноза по Redis и по прямой передаче исходных признаков совпали.'
    ]: doc.add_paragraph(text,style='List Bullet')
    para(f'Покрытие модулей src и api: {coverage:.1f}%. Исходная модель Random Forest сохранена: test macro-F1 0,9414, balanced accuracy 0,9297. Новая инфраструктура не требует переобучения модели.')
    heading('Демонстрация на защите')
    numbering=doc.part.numbering_part.element
    abstract=next(a for a in numbering.findall(qn('w:abstractNum'))
        if any(p.get(qn('w:val'))=='ListNumber' for p in a.iter(qn('w:pStyle'))))
    num_id=max(int(n.get(qn('w:numId'))) for n in numbering.findall(qn('w:num')))+1
    num=OxmlElement('w:num');num.set(qn('w:numId'),str(num_id))
    abstract_id=OxmlElement('w:abstractNumId');abstract_id.set(qn('w:val'),abstract.get(qn('w:abstractNumId')));num.append(abstract_id)
    override=OxmlElement('w:lvlOverride');override.set(qn('w:ilvl'),'0')
    start=OxmlElement('w:startOverride');start.set(qn('w:val'),'1');override.append(start);num.append(override);numbering.append(num)
    for text in [
        'Запустить docker compose up -d --build и проверить состояние сервисов.',
        'Выполнить prepare, db, enrich и backfill через служебный контейнер pipeline.',
        'Отправить данные командой python -m src.streaming produce --limit 1000 и показать логи consumer.',
        'Вызвать GET /features/0 и POST /predict/stored/0. Объяснить порядок commit и поведение при повторной доставке.'
    ]:
        paragraph=doc.add_paragraph(text,style='List Number')
        props=paragraph._p.get_or_add_pPr();num_props=OxmlElement('w:numPr')
        level=OxmlElement('w:ilvl');level.set(qn('w:val'),'0');num_props.append(level)
        num_ref=OxmlElement('w:numId');num_ref.set(qn('w:val'),str(num_id));num_props.append(num_ref);props.append(num_props)
    heading('Перед сдачей')
    para('Перенести нужные разделы дополнения в редактируемый основной отчёт и актуализировать слайды. Согласовать оригинальную тему с наставником и опубликовать репозиторий в выбранном GitHub-аккаунте. Пользовательский A/B остаётся планом будущего пилота.')
    doc.core_properties.title='Kafka и Feature Store — дополнение к отчёту'
    doc.save('docs/streaming_addendum.docx')

if __name__=='__main__':main()

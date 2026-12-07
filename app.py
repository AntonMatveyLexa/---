import streamlit as st
from pypdf import PdfReader
import docx
from openai import OpenAI

# Настройка страницы
st.set_page_config(page_title="ИИ-Аудитор Договоров", page_icon="⚖️", layout="wide")

st.title("⚖️ ИИ-Аудитор трудовых договоров учителей")
st.write("Загрузите ваш реальный трудовой договор. ИИ проверит его по базе правил и выдаст три блока рекомендаций.")

# --- ФУНКЦИЯ ЧТЕНИЯ ФАЙЛОВ ---
def extract_text(file):
    text = ""
    if file.name.endswith(".pdf"):
        reader = PdfReader(file)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    elif file.name.endswith(".docx"):
        doc = docx.Document(file)
        for para in doc.paragraphs:
            text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + "\n"
    elif file.name.endswith(".txt"):
        text = file.read().decode("utf-8")
    return text

# --- ИНТЕРФЕЙС ---
uploaded_file = st.file_uploader("Загрузите документ (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])

if uploaded_file is not None:
    st.success(f"Файл {uploaded_file.name} успешно загружен!")
    
    # Кнопка запуска анализа
    if st.button("Проверить договор", type="primary"):
        text = extract_text(uploaded_file)
        
        if len(text.strip()) < 100:
            st.error("Не удалось прочитать текст. Возможно, это скан (картинка) или пустой файл. Нужен PDF с текстовым слоем или DOCX.")
        else:
            with st.spinner("DeepSeek анализирует ваш договор... Это займет около 15 секунд."):
                try:
                    # Подключение к DeepSeek
                    client = OpenAI(
                        api_key=st.secrets["DEEPSEEK_API_KEY"], 
                        base_url="https://api.deepseek.com"
                    )
                    
                    # Промпт (инструкция для ИИ)
                    prompt = f"""
                    Ты — профессиональный юрист по трудовому праву РФ. 
                    Твоя задача — проанализировать трудовой договор учителя и сформировать отчет строго по трем блокам.
                    
                    Блок 1: Что написано в договоре. Найди обязательные условия (должность, оклад, учебная нагрузка, отпуск). Укажи, что есть, а чего нет.
                    Блок 2: Если в договоре есть ссылки на ЛНА (Положение об оплате труда, Правила внутреннего распорядка и т.д.) — напиши, что именно нужно запросить у школы и на что обратить внимание.
                    Блок 3: Если ссылок нет — напиши, какие документы учителю нужно запросить, чтобы защитить свои права.
                    
                    Опирайся на Трудовой кодекс РФ и ФЗ "Об образовании". Не выдумывай факты, используй только текст договора.
                    Если условие неполное, напиши это.
                    
                    Текст договора:
                    {text}
                    """
                    
                    response = client.chat.completions.create(
                        model="deepseek-chat",
                        messages=[
                            {"role": "system", "content": "Ты опытный юрист. Отвечай структурированно, используй Markdown для заголовков и списков."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.2 # Делаем ответ более точным, меньше творчества
                    )
                    
                    st.markdown("---")
                    st.markdown("### 📋 Результат анализа")
                    st.markdown(response.choices[0].message.content)
                    st.info("⚠️ Внимание: это ИИ-ассистент. Его выводы не являются официальным юридическим заключением.")
                    
                except Exception as e:
                    st.error(f"Ошибка при обращении к DeepSeek: {e}")
                    st.write("Проверьте, правильно ли введен API-ключ в настройках сайта.")

# Предупреждение о безопасности
st.markdown("---")
st.caption("🔒 Безопасность: Текст вашего документа отправляется в защищенный API DeepSeek только для анализа и не сохраняется на сервере.")

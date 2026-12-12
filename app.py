import copy
import time
import streamlit as st
from test_kandinsky import get_access_token, generate_image, AUTH_KEY, SCOPE

st.set_page_config(page_title="Нейро-Архитектор", page_icon="🏛️", layout="wide")

if "history" not in st.session_state:
    st.session_state.history = None
if "current_image" not in st.session_state:
    st.session_state.current_image = None
if "last_prompt" not in st.session_state:
    st.session_state.last_prompt = ""
if "gallery" not in st.session_state:
    st.session_state.gallery = []
if "token" not in st.session_state:
    st.session_state.token = None
if "token_time" not in st.session_state:
    st.session_state.token_time = 0


def get_cached_token():
    if st.session_state.token is None or (time.time() - st.session_state.token_time > 1500):
        st.session_state.token = get_access_token(AUTH_KEY, SCOPE)
        st.session_state.token_time = time.time()
    return st.session_state.token


st.title("🏛️ Нейро-Архитектор")
st.subheader("ИИ-ассистент для дизайна интерьеров и быстрого перехода в 3D")

with st.sidebar:
    st.header("⚙️ Параметры генерации")
    style = st.selectbox(
        "Стиль интерьера:",
        ["Минимализм", "Скандинавский", "Лофт", "Хай-тек / Киберпанк", "Классика"]
    )
    room_type = st.selectbox(
        "Тип помещения:",
        ["Гостиная", "Спальня", "Рабочий кабинет", "Кухня", "Офис"]
    )
user_details = st.text_input(
    "Опиши детали (мебель, освещение, цвета):",
    placeholder="Например: панорамные окна, большой серый диван, торшер и деревянный стол"
)

if st.button("✨ Сгенерировать новый концепт", type="primary"):
    if not user_details:
        st.warning("Пожалуйста, напиши хотя бы пару слов об интерьере!")
    else:
        full_prompt = f"Нарисуй: {room_type}, стиль {style}, {user_details}"
        with st.spinner("Визуализируем ваше пространство..."):
            try:
                token = get_cached_token()
                saved_file, new_history = generate_image(full_prompt, token, history=None)
                
                if saved_file:
                    st.session_state.current_image = saved_file
                    st.session_state.history = new_history
                    st.session_state.last_prompt = full_prompt
                    st.session_state.gallery.append({
                        "image": saved_file,
                        "prompt": full_prompt,
                        "history": copy.deepcopy(new_history)
                    })
                else:
                    st.error("Запрос отклонён фильтром или сервер не вернул картинку. Попробуй изменить описание.")
            except Exception as e:
                if "429" in str(e):
                    st.warning("Слишком много запросов к серверу Сбера. Подожди 1–2 минуты и нажми кнопку снова.")
                else:
                    st.error(f"Ошибка: {e}")

if st.session_state.current_image:
    st.divider()
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col2:
        st.success("Концепт готов!")
        st.write(f"**Запрос:** {st.session_state.last_prompt}")
        
        st.subheader("🎨 Доработать изображение")
        with st.form("edit_form", clear_on_submit=True):
            edit_prompt = st.text_input(
                "Что изменить?",
                placeholder="Например: замени диван на изумрудный, добавь больше растений"
            )
            submitted = st.form_submit_button("🔄 Применить правки")
            
        if submitted:
            if not edit_prompt:
                st.warning("Напиши, что именно нужно поправить.")
            else:
                with st.spinner("Вносим изменения в интерьер..."):
                    try:
                        token = get_cached_token()
                        edited_file, updated_history = generate_image(
                            edit_prompt, token, history=copy.deepcopy(st.session_state.history)
                        )
                        if edited_file:
                            new_prompt_text = f"{st.session_state.last_prompt} → Правка: {edit_prompt}"
                            st.session_state.current_image = edited_file
                            st.session_state.history = updated_history
                            st.session_state.last_prompt = new_prompt_text
                            st.session_state.gallery.append({
                                "image": edited_file,
                                "prompt": new_prompt_text,
                                "history": copy.deepcopy(updated_history)
                            })
                        else:
                            st.error("Не удалось применить правку. Попробуй сформулировать иначе.")
                    except Exception as e:
                        if "429" in str(e):
                            st.warning("Слишком много запросов к серверу. Подожди 1–2 минуты.")
                        else:
                            st.error(f"Ошибка при правке: {e}")

        st.divider()
        
        with open(st.session_state.current_image, "rb") as file:
            st.download_button(
                label="📥 Скачать актуальный рендер",
                data=file,
                file_name=st.session_state.current_image,
                mime="image/jpeg"
            )
            
        st.button("🚀 Отправить в Blender для сборки 3D-сцены (В разработке)")

    with col1:
        st.image(st.session_state.current_image, caption="Текущий 2D-концепт", use_container_width=True)

# История генераций
if len(st.session_state.gallery) > 1:
    st.divider()
    st.subheader("🕒 История генераций (выбери удачный вариант)")
    
    cols = st.columns(4)
    for idx, item in enumerate(reversed(st.session_state.gallery)):
        real_index = len(st.session_state.gallery) - 1 - idx
        with cols[idx % 4]:
            st.image(item["image"], use_container_width=True)
            st.caption(f"Версия #{real_index + 1}")
            
            if item["image"] != st.session_state.current_image:
                if st.button("↩️ Выбрать", key=f"restore_{real_index}"):
                    st.session_state.current_image = item["image"]
                    st.session_state.last_prompt = item["prompt"]
                    st.session_state.history = copy.deepcopy(item["history"])
                    st.rerun()
            else:
                st.markdown("**✅ Выбрана сейчас**")

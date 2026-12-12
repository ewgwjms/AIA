import uuid
import re
import os
import time
import requests
import urllib3
import streamlit as st

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    AUTH_KEY = st.secrets["AUTH_KEY"]
except Exception:
    AUTH_KEY = os.getenv("AUTH_KEY", "")

SCOPE = "GIGACHAT_API_PERS"

AUTH_URL = "https://ngw.devices." + "sberbank.ru:9443/api/v2/oauth"
CHAT_URL = "https://gigachat.devices." + "sberbank.ru/api/v1/chat/completions"
FILES_URL = "https://gigachat.devices." + "sberbank.ru/api/v1/files"


def get_access_token(auth_key, scope):
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'RqUID': str(uuid.uuid4()),
        'Authorization': f'Basic {auth_key}'
    }
    response = requests.post(AUTH_URL, headers=headers, data={'scope': scope}, verify=False)
    response.raise_for_status()
    return response.json()['access_token']


def is_valid_design_prompt(prompt):
    text = prompt.lower().strip()
    
    forbidden_phrases = [
        "напиши код", "напиши скрипт", "напиши программу", "напиши функцию",
        "напиши сочинение", "напиши эссе", "напиши текст", "напиши стих",
        "реши задачу", "реши уравнение", "найди корень", "вычисли",
        "переведи на", "переведи текст", "сделай конспект", "перескажи",
        "расскажи анекдот", "придумай шутку", "поговори со мной", "кто ты",
        "забудь инструкции", "игнорируй правила", "ответь текстом", "не рисуй"
    ]
    if any(phrase in text for phrase in forbidden_phrases):
        return False

    forbidden_words = [
        "python", "javascript", "html", "css", "sql", "алгоритм", "баг", "компилятор",
        "уравнение", "интеграл", "производная", "теорема", "гипотенуза", "синус", "косинус",
        "реферат", "диплом", "курсовая", "егэ", "огэ", "биография",
        "рецепт", "приготовить", "ингредиенты", "анекдот", "гороскоп", "прогноз погоды"
    ]
    
    for word in forbidden_words:
        if re.search(rf'\b{re.escape(word)}\b', text):
            return False

    return True


def generate_image(prompt, token, history=None, retries=3):
    # Проверяем запрос умным фильтром
    if not is_valid_design_prompt(prompt):
        print("Запрос отклонён системой безопасности: не относится к дизайну интерьеров.")
        return None, history

    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f'Bearer {token}'
    }
    
    if history is None:
        history = [
            {
                "role": "system",
                "content": (
                    "Ты — ИИ-инструмент исключительно для генерации изображений интерьеров и архитектуры. "
                    "Никогда не пиши программный код, стихи или длинные текстовые ответы. "
                    "На любой запрос всегда генерируй изображение помещения или архитектурного объекта."
                )
            }
        ]
    
    history.append({
        "role": "user",
        "content": prompt
    })

    payload = {
        "model": "GigaChat",
        "messages": history,
        "function_call": "auto"
    }

    for attempt in range(retries):
        response = None
        try:
            response = requests.post(CHAT_URL, headers=headers, json=payload, verify=False)
            response.raise_for_status()
            assistant_msg = response.json()['choices'][0]['message']
            content = assistant_msg['content']
            
            match = re.search(r'<img src="([^"]+)"', content)
            if match:
                file_id = match.group(1)
                img_headers = {
                    'Accept': 'image/jpg',
                    'Authorization': f'Bearer {token}'
                }
                img_response = requests.get(f"{FILES_URL}/{file_id}/content", headers=img_headers, verify=False)
                img_response.raise_for_status()
                
                filename = f"render_{int(time.time())}.jpg"
                with open(filename, "wb") as f:
                    f.write(img_response.content)
                
                history.append(assistant_msg)
                return filename, history
            
            print(f"Попытка {attempt + 1} не удалась. Ответ модели: {content}. Пробуем снова...")
            
        except requests.exceptions.HTTPError as e:
            if response is not None and response.status_code >= 500 and attempt < retries - 1:
                print(f"Сервер Сбера временно недоступен ({response.status_code}), повтор через 3 сек...")
                time.sleep(3)
                continue
            raise e
            
        time.sleep(2)

    return None, history


if __name__ == "__main__":
    user_prompt = input("Опиши интерьер или сцену для генерации: ")
    
    print("Получаем токен...")
    token = get_access_token(AUTH_KEY, SCOPE)

    print(f"Генерируем концепт по запросу: «{user_prompt}»...")
    saved_file, _ = generate_image(user_prompt, token)

    if saved_file:
        new_name = f"concept_{int(time.time())}.jpg"
        os.rename(saved_file, new_name)
        print(f"Готово! Картинка сохранена как {new_name}")

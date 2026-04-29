import os
import google.generativeai as genai
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# 🔑 ВСТАВЬ СВОЙ КЛЮЧ
API_KEY = "AIzaSyAJQJF9DQgNDJmPeJgdDE7E9N4BGpy2wJM"
genai.configure(api_key=API_KEY)


# --- ВЫБОР МОДЕЛИ ---
def select_best_model():
    try:
        available = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        for p in ['models/gemini-1.5-flash', 'models/gemini-1.5-pro', 'models/gemini-pro']:
            if p in available:
                return genai.GenerativeModel(p)
        return genai.GenerativeModel(available[0])
    except:
        return genai.GenerativeModel('gemini-1.5-flash')


model = select_best_model()


@app.route('/')
def home():
    return render_template('index.html')


# --- ГЛАВНЫЙ AI ---
@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.json
        user_text = data.get('text', '')

        if not user_text:
            return jsonify({"success": False, "error": "No text provided"})

        prompt = f"""
        TASK:

        1. Write a SHORT summary (4-5 sentences).

        |||

        2. Create quiz:

        - 3 Multiple Choice Questions:
          Format EXACTLY:
          [Q] Question text
          A) option
          B) option
          C) option

        - 2 Open Questions:

          IF topic is math / physics / technical:
          → make them as PROBLEM-SOLVING TASKS (numbers, logic, formulas)

          IF topic is literature / history / theory:
          → make them as THINKING QUESTIONS (explain, analyze, why)

          Format:
          [O] Question text

        |||

        3. Answer keys (STRICT FORMAT):
        1:A, 2:B, 3:C, 4:answer text, 5:answer text


        RULES:

        - Use EXACTLY TWO "|||"
        - NO markdown (**, ##, *)
        - Same language as input
        - Keep answers SHORT but correct
        - Open answers should represent IDEAS, not exact phrasing


        INPUT:
        {user_text}
        """

        response = model.generate_content(prompt)

        clean_text = (
            response.text
            .replace('**', '')
            .replace('##', '')
            .replace('*', '')
            .replace('```', '')
            .strip()
        )

        if clean_text.count("|||") < 2:
            return jsonify({"success": False, "error": "AI format error. Retry."})

        return jsonify({"success": True, "data": clean_text})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


# --- ПРОВЕРКА ОТКРЫТЫХ ОТВЕТОВ (СМЫСЛ!!!) ---
@app.route('/check_open', methods=['POST'])
def check_open():
    try:
        data = request.json

        user_answer = data.get('user_answer', '')
        reference = data.get('reference', '')
        question = data.get('question', '')

        if not user_answer:
            return jsonify({"result": "INCORRECT | No answer"})

        check_prompt = f"""
        Evaluate the student's answer BASED ON MEANING, not exact words.

        Question:
        {question}

        Correct Answer (reference idea):
        {reference}

        Student Answer:
        {user_answer}


        RULES:

        - Focus on IDEA similarity
        - Ignore wording differences
        - If idea matches → CORRECT
        - If partially correct → PARTIAL
        - If wrong → INCORRECT

        FORMAT (STRICT):
        CORRECT | short feedback
        OR
        PARTIAL | short feedback
        OR
        INCORRECT | short feedback
        """

        response = model.generate_content(check_prompt)

        result = (
            response.text
            .replace('**', '')
            .replace('*', '')
            .strip()
        )

        return jsonify({"result": result})

    except Exception as e:
        return jsonify({"result": f"INCORRECT | Server error: {str(e)}"})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
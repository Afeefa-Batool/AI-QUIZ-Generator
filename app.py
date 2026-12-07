import streamlit as st
from groq import Groq
import json
import os

# Page configuration
st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

st.title("🧠 AI Quiz Generator")
st.markdown("Generate custom multiple-choice quizzes instantly using **Groq** free-tier models.")

# Sidebar for API Key & Settings
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("Enter your Groq API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))
    model_name = st.selectbox(
        "Select Model",
        [
            "openai/gpt-oss-20b",
            "openai/gpt-oss-120b",
            "qwen/qwen3.8-27b",
            "llama-3.1-8b-instant"
        ],
        index=0,
        help="openai/gpt-oss-20b and openai/gpt-oss-120b are available on Groq's free developer tier."
    )
    st.markdown("---")
    st.markdown("Get a free API key at [console.groq.com](https://console.groq.com)")

# Main inputs
col1, col2 = st.columns([2, 1])
with col1:
    topic = st.text_input("Quiz Topic", placeholder="e.g., Python Lists, World War II, Quantum Computing")
with col2:
    num_questions = st.number_input("Number of Questions", min_value=1, max_value=15, value=5)

difficulty = st.select_slider("Difficulty Level", options=["Beginner", "Intermediate", "Advanced"], value="Intermediate")

def generate_quiz(client, topic, num_questions, difficulty, model):
    prompt = f"""Generate a {difficulty} level multiple-choice quiz on the topic: "{topic}".
Create exactly {num_questions} questions.

Return the output strictly as a valid JSON object with the following structure:
{{
  "quiz": [
    {{
      "question": "Question text here?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Exact string matching the correct option",
      "explanation": "Brief explanation of why this answer is correct."
    }}
  ]
}}
Do not include any markdown formatting or extra text outside the JSON."""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful educational assistant that generates structured JSON quizzes."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)

# Initialize session state
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False

# Generate Button
if st.button("Generate Quiz", type="primary", use_container_width=True):
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic.")
    else:
        with st.spinner(f"Generating your quiz with {model_name}..."):
            try:
                client = Groq(api_key=api_key)
                data = generate_quiz(client, topic, num_questions, difficulty, model_name)
                st.session_state.quiz_data = data.get("quiz", [])
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Display Quiz Form
if st.session_state.quiz_data:
    st.markdown("---")
    with st.form("quiz_form"):
        user_answers = {}
        for idx, item in enumerate(st.session_state.quiz_data):
            st.subheader(f"Q{idx + 1}. {item['question']}")
            user_answers[idx] = st.radio(
                "Choose an answer:",
                item["options"],
                key=f"q_{idx}",
                index=None,
                label_visibility="collapsed"
            )
            st.markdown("")

        submitted = st.form_submit_button("Submit Answers", type="primary")
        if submitted:
            st.session_state.submitted = True

    # Show Results
    if st.session_state.submitted:
        score = 0
        total = len(st.session_state.quiz_data)
        st.markdown("---")
        st.header("📊 Results")

        for idx, item in enumerate(st.session_state.quiz_data):
            selected = st.session_state.get(f"q_{idx}")
            correct = item["answer"]

            if selected == correct:
                score += 1
                st.success(f"**Q{idx + 1}: Correct!** ({correct})")
            else:
                st.error(f"**Q{idx + 1}: Incorrect.** Your answer: {selected or 'None'} | Correct answer: **{correct}**")

            with st.expander("See Explanation"):
                st.write(item.get("explanation", "No explanation provided."))

        st.metric(label="Final Score", value=f"{score} / {total}", delta=f"{round((score/total)*100)}%")

import os
from typing import Literal

import streamlit as st
from groq import Groq

# ---------- PAGE CONFIG ----------

st.set_page_config(
    page_title="AI Email Styler",
    page_icon="📧",
    layout="centered",  # good for both desktop & mobile
)


# ---------- ORANGE THEME + DARKER BACKGROUND ----------

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #fed7aa 0%, #ffedd5 35%, #fef3c7 100%);
        color: #111827;
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .main-card {
        background: #fef3c7;  /* warm soft yellow/orange */
        border-radius: 18px;
        padding: 18px 18px 16px;
        border: 1px solid rgba(248,113,22,0.4);
        box-shadow: 0 16px 40px rgba(180,83,9,0.35);
        max-width: 750px;
        margin: 0 auto;
    }

    .header-title {
        font-size: 1.7rem;
        font-weight: 750;
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.25rem;
        color: #9a3412;
    }

    .header-subtitle {
        color: #4b5563;
        font-size: 0.9rem;
        margin-bottom: 0.7rem;
    }

    .tag-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 4px;
    }

    .tag-pill {
        padding: 3px 10px;
        border-radius: 999px;
        background: #fffbeb;
        border: 1px solid rgba(248,153,59,0.7);
        font-size: 0.7rem;
        color: #9a3412;
    }

    .section-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        font-weight: 650;
        color: #6b7280;
        margin-bottom: 4px;
        margin-top: 10px;
    }

    .styled-output {
        background: #fff7ed;
        border-radius: 14px;
        border: 1px solid rgba(248,153,59,0.8);
        padding: 10px 12px;
        font-size: 0.93rem;
        margin-top: 4px;
        white-space: pre-wrap;
        color: #111827;
    }

    .footer-note {
        color: #6b7280;
        font-size: 0.75rem;
        margin-top: 8px;
        text-align: right;
    }

    /* Make widgets nice on mobile */
    [data-testid="stTextInput"] > div > div > input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] > div > div > div,
    [data-testid="stRadio"] > div {
        font-size: 0.92rem;
    }

    /* ORANGE INPUT FIELDS */
    [data-testid="stTextInput"] > div > div > input,
    [data-testid="stTextArea"] textarea {
        background-color: #fffbeb !important;
        border: 1px solid rgba(248,153,59,0.9) !important;
        border-radius: 10px !important;
        color: #111827 !important;
    }
    [data-testid="stTextInput"] > div > div > input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder {
        color: #9ca3af !important;
    }

    /* Selectbox & radio background */
    [data-testid="stSelectbox"] > div > div > div {
        background-color: #fffbeb !important;
        border-radius: 10px !important;
        border: 1px solid rgba(248,153,59,0.9) !important;
    }

    /* Style primary button (orange) */
    button[kind="primary"] {
        background: linear-gradient(135deg, #fb923c, #f97316);
        color: white;
        border: none;
        font-weight: 600;
        border-radius: 999px;
    }
    button[kind="primary"]:hover {
        background: linear-gradient(135deg, #f97316, #ea580c);
        color: white;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- LLM HELPER ----------

def get_groq_client() -> Groq:
    """Create a Groq client using the GROQ_API_KEY environment variable."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        st.error(
            "GROQ_API_KEY is not set.\n\n"
            "Create a free API key in the Groq console, then set it:\n\n"
            "Windows PowerShell:\n"
            '  $env:GROQ_API_KEY="gsk-your-key-here"\n\n'
            "macOS / Linux:\n"
            '  export GROQ_API_KEY="gsk-your-key-here"'
        )
        st.stop()
    return Groq(api_key=api_key)


def build_system_prompt(
    email_style: str,
    length_pref: Literal["keep", "shorter", "longer"],
    language: str,
) -> str:
    return (
        "You are an expert email assistant that rewrites emails while keeping the original meaning.\n\n"
        "Goals:\n"
        f"- Apply this style: {email_style}\n"
        f"- Target language: {language}\n"
        "- Fix grammar, spelling, and clarity.\n"
        "- Keep key facts, dates, numbers, and names.\n"
        "- Do NOT invent new information.\n"
        "- Preserve any bullet points or lists when useful.\n"
        "- Adapt tone to match the chosen style.\n"
        "\n"
        "Length preference:\n"
        f"- If preference is 'keep': keep roughly same length.\n"
        f"- If preference is 'shorter': compress and remove fluff.\n"
        f"- If preference is 'longer': add a bit more polite detail and smooth transitions.\n"
    )


def build_user_prompt(
    raw_email: str,
    recipient_role: str,
    subject_hint: str,
    extra_instructions: str,
    length_pref: str,
) -> str:
    parts = ["Rewrite the following email according to the style and rules given above.\n"]
    if recipient_role:
        parts.append(f"Recipient role: {recipient_role}\n")
    if subject_hint:
        parts.append(f"Suggested subject or topic: {subject_hint}\n")
    if extra_instructions:
        parts.append(f"Extra instructions from user: {extra_instructions}\n")
    parts.append(f"Length preference: {length_pref}\n\n")
    parts.append("ORIGINAL EMAIL:\n")
    parts.append(raw_email.strip())
    return "\n".join(parts)


def generate_styled_email(
    client: Groq,
    raw_email: str,
    email_style: str,
    length_pref: Literal["keep", "shorter", "longer"],
    language: str,
    recipient_role: str,
    subject_hint: str,
    extra_instructions: str,
    temperature: float = 0.3,
) -> str:
    system_prompt = build_system_prompt(
        email_style=email_style,
        length_pref=length_pref,
        language=language,
    )
    user_prompt = build_user_prompt(
        raw_email=raw_email,
        recipient_role=recipient_role,
        subject_hint=subject_hint,
        extra_instructions=extra_instructions,
        length_pref=length_pref,
    )

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )

    return response.choices[0].message.content.strip()


# ---------- MAIN APP ----------

def main() -> None:
    st.markdown(
        """
        <div class="main-card">
            <div class="header-title">
                📧 AI Email Styler
            </div>
            <div class="header-subtitle">
                Paste a rough email, choose a style, and get a polished version ready to send.
                Designed to work nicely on desktop and mobile.
            </div>
            <div class="tag-row">
                <span class="tag-pill">Formal · Friendly · Casual</span>
                <span class="tag-pill">Apology · Follow-up · Sales</span>
                <span class="tag-pill">Groq · Llama 3.1</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")  # small spacer

    st.markdown('<div class="main-card">', unsafe_allow_html=True)

    # --- Original email ---
    st.markdown('<div class="section-label">Original email</div>', unsafe_allow_html=True)
    raw_email = st.text_area(
        "",
        height=220,
        placeholder=(
            "Type or paste your email here...\n\n"
            "Example:\n"
            "hi john,\n"
            "sorry for the late reply, i've been busy. can we move our meeting to tomorrow?\n"
            "thanks"
        ),
    )

    # --- Style & options ---
    st.markdown('<div class="section-label">Style</div>', unsafe_allow_html=True)
    style_choice = st.selectbox(
        "",
        [
            "Professional & formal",
            "Friendly & warm",
            "Short & concise",
            "Apology email",
            "Follow-up email",
            "Sales / outreach",
            "Interview-related",
            "Custom (use extra instructions)",
        ],
    )

    st.markdown('<div class="section-label">Recipient (optional)</div>', unsafe_allow_html=True)
    recipient_role = st.text_input(
        "",
        placeholder="e.g. Hiring manager, Client, Team lead, Teacher...",
    )

    st.markdown('<div class="section-label">Subject / topic (optional)</div>', unsafe_allow_html=True)
    subject_hint = st.text_input(
        "",
        placeholder="e.g. Regarding our meeting tomorrow",
    )

    st.markdown('<div class="section-label">Language</div>', unsafe_allow_html=True)
    language = st.selectbox(
        "",
        ["English", "Amharic", "Other"],
        index=0,
    )

    st.markdown('<div class="section-label">Length preference</div>', unsafe_allow_html=True)
    length_pref_label = st.radio(
        "",
        ["Keep similar length", "Shorter", "Longer"],
        index=0,
        horizontal=True,
    )
    length_pref_map = {
        "Keep similar length": "keep",
        "Shorter": "shorter",
        "Longer": "longer",
    }
    length_pref_value = length_pref_map[length_pref_label]

    st.markdown('<div class="section-label">Extra instructions (optional)</div>', unsafe_allow_html=True)
    extra_instructions = st.text_area(
        "",
        height=90,
        placeholder="e.g. 'mention deadline Friday', 'sound more confident but still polite', ...",
    )

    st.markdown("---")

    col_btn, col_temp = st.columns([2, 1])
    with col_btn:
        generate_clicked = st.button("✨ Rewrite email", type="primary", use_container_width=True)
    with col_temp:
        temperature = st.slider(
            "Creativity",
            min_value=0.0,
            max_value=1.0,
            value=0.3,
            step=0.05,
        )

    # --- Output ---
    st.markdown('<div class="section-label">Styled email</div>', unsafe_allow_html=True)
    styled_placeholder = st.empty()

    if generate_clicked:
        if not raw_email.strip():
            st.warning("Please paste or type an email to rewrite.")
        else:
            client = get_groq_client()
            with st.spinner("Styling your email..."):
                try:
                    result = generate_styled_email(
                        client=client,
                        raw_email=raw_email,
                        email_style=style_choice,
                        length_pref=length_pref_value,
                        language=language,
                        recipient_role=recipient_role,
                        subject_hint=subject_hint,
                        extra_instructions=extra_instructions,
                        temperature=temperature,
                    )
                except Exception as e:
                    result = (
                        "⚠️ Error while calling the Groq API:\n\n"
                        f"`{type(e).__name__}: {e}`"
                    )

            styled_placeholder.markdown(
                f"<div class='styled-output'>{result}</div>",
                unsafe_allow_html=True,
            )

    st.markdown(
        "<div class='footer-note'>Always review before sending · Generated with AI</div>",
        unsafe_allow_html=True,
    )

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()

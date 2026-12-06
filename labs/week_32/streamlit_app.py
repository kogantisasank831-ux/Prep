"""A minimal Streamlit chat front end for the Week 32 service.

Optional: ``pip install streamlit`` then, with the API running,
``streamlit run labs/week_32/streamlit_app.py``. The UI only calls the API;
it holds no prompts, keys or retrieval logic of its own.
"""

from __future__ import annotations

import importlib
import json
import os
import urllib.request
from typing import Any

API_URL = os.environ.get("W32_API_URL", "http://localhost:8032")


def ask(question: str, timeout: float = 10.0) -> dict[str, Any]:
    request = urllib.request.Request(
        f"{API_URL}/v1/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        payload: dict[str, Any] = json.loads(response.read())
    return payload


def main() -> None:
    st: Any = importlib.import_module("streamlit")
    st.title("Supplier policy assistant")
    if "history" not in st.session_state:
        st.session_state.history = []
    for role, text in st.session_state.history:
        st.chat_message(role).write(text)
    question = st.chat_input("Ask about supplier policies")
    if question:
        st.chat_message("user").write(question)
        reply = ask(question)
        shown = reply["answer"]
        if reply["sources"]:
            shown += "\n\nSources: " + ", ".join(reply["sources"])
        st.chat_message("assistant").write(shown)
        st.session_state.history += [("user", question), ("assistant", shown)]


if __name__ == "__main__":
    main()

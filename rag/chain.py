"""Compatibility entry point for the shared documentary answer pipeline."""


def answer(question, k=3):
    from agent.agent import ask

    text, pages, _, _ = ask(question, thread_id=None, k=k)
    return text, pages

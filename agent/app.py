"""CLI entry point."""

from __future__ import annotations

from agent.supervisor import SupervisorAgent


def main() -> None:
    print("Walmart Governed Multi-Agent Support System")
    agent = SupervisorAgent()

    while True:
        user_input = input("User: ").strip()

        if user_input.lower() in {"exit", "quit"}:
            break

        result = agent.run(user_input, session_id="demo", customer_id="C001")
        print("Agent:", result.answer)


if __name__ == "__main__":
    main()

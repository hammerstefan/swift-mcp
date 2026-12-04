default:
    @just --list

# Start an interactive, temporary Swift MCP and Copilot session.
quickstart:
    @exec bash scripts/quickstart-wizard.sh

# Start Swift MCP and launch and connect the quickstart Workshop.
quickstart-serve:
    exec bash scripts/quickstart.sh

# Run Copilot in the quickstart Workshop using the caller key identified by KEY_ID.
quickstart-copilot:
    exec bash scripts/quickstart-copilot.sh

# Disconnect the quickstart token and tunnel and stop the quickstart Workshop.
quickstart-stop:
    exec bash scripts/quickstart-stop.sh

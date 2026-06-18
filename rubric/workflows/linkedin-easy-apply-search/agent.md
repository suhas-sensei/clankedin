# Clankedin Runner

The runner is a Python Selenium process in the `runner` Docker service. It does not store LinkedIn credentials in code, environment variables, or chat. Authentication is created by manual login in the isolated browser and persisted in the Docker `chrome-profile` named volume.

Applications are not submitted automatically. The output files are intended for review before any next action.


# Project Alsey
A Project to track chat messages sent across public lobbies in [Slay.one](https://slay.one). The goal of this project is to keep track of players being toxic in the community via chat messages.

This program is built to respect Slay.one's servers as much as possible and to prevent them crashing. Due to the nature of how fragile the server code is, there are a few systems in place to
safely disconnect and leave lobbies when needed to. Additionally this program uses on average 150 - 200GB of network bandwidth a month so keep that in mind.

# Running the program

Create a virtual environment
`python -m venv .venv`

Activate the environment
`./".venv/Scripts/activate"`

Get required packages (for now just websocket-client)
`pip install -r requirements.txt`

Finally run Alsey
`python alsey.py`

(or by just running the batch file)

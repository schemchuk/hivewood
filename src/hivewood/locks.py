"""Locks shared by the bot's two threads: the clock's long work and his taps (T95)."""

import threading

# queue.yaml is read, changed and committed as one step, and git takes one commit at a time.
REPO = threading.RLock()
# A tap that opens a rejection and the clock that repairs a lost prompt must not both ask.
DECISION = threading.RLock()

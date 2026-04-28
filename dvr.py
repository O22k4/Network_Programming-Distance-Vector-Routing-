# This code demonstrates distance vector routing ()
# Each router knows its neighbour
# Exchange of routing table information
# just as DVR technique the three routers learns the shortest path
# Eventually they all record a stable routing table  or state of convergence


import socket # Enables the UDP communication (enables the usage of computer ports (5000))
import threading  # allows routers (terminals) to send and rver info at the same time
import json    # formating the routing table messages or a scaffold to provide clear formatted messages.
import time    # provides timings for convergence timings (records the time of every router)
import sys   # reads the command line arguments

# Import the required libraries

# ==============================
# ARGUMENT CHECK
# ==============================
if len(sys.argv) < 3:   # command-line set-up (to enable the reading of the lines under it)
    print("Usage: python dvr.py <ID> <PORT> [NEIGHBORS]")
    print("Example: Network_Assessment_2.py A 5001 B:5002:1 C:5003:4")
    sys.exit(1)

ROUTER_ID = sys.argv[1]
PORT = int(sys.argv[2])

# ==============================
# NEIGHBOR CONFIGURATION
# ==============================

#this fun allow routers to know its neighbours (the neigbouring router terminals)
neighbors = {}

for arg in sys.argv[3:]:
    name, port, cost = arg.split(":")
    neighbors[name] = ("localhost", int(port), int(cost))

# ==============================
# ROUTING TABLE (produces the routing table information for each router/terminal)
# ==============================
routing_table = {}

routing_table[ROUTER_ID] = {"cost": 0, "next_hop": "-"}

for n in neighbors:
    routing_table[n] = {
        "cost": neighbors[n][2],
        "next_hop": n
    }

lock = threading.Lock() #it prevent data corruptions by locking other updates to enable 1 router to be updated

# ==============================
# CONVERGENCE CONTROL (control of the router table convergence point)
# ==============================
last_update_time = time.time()
CONVERGENCE_TIMEOUT = 15  # seconds without changes → converged
converged = False

# ==============================
# the def send_update function () sends the update for each router/terminal to the neighbouring router terminals
# ==============================
def send_updates():
    global converged

    while True:
        if converged:
            time.sleep(1)
            continue

        message = {
            "sender": ROUTER_ID,
            "table": routing_table
        }

        print(f"\n Router {ROUTER_ID} SENDING update:")
        print(json.dumps(message, indent=2))

        data = json.dumps(message).encode() # enables the formating of the messages

        for neighbor, (host, port, _) in neighbors.items():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.sendto(data, (host, port))
            s.close()

        time.sleep(5)

# ==============================
# This function enables receiving of updates from the neighbouring routers
# ==============================
def receive_updates():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("localhost", PORT))

    while True:
        data, addr = s.recvfrom(4096)
        message = json.loads(data.decode())

        print(f"\n Router {ROUTER_ID} RECEIVED message from {message['sender']}")
        print(json.dumps(message, indent=2))

        update_table(message)

# ==============================
# DISTANCE VECTOR UPDATE LOGIC (The function demonstrates distance vector routing logic)
# each terminal updates their routing table information
# terminal sends their routing table information to the neighbouring routers
# the neighbouring routers receives the updates  and get the cost for the neighbouring terminals
# Each terminal sends the routing information to the neighbouring routers
# A convergence routing table is created by each terminal and recorded by all the terminals
# ==============================
def update_table(message):
    global last_update_time

    sender = message["sender"]
    sender_table = message["table"]

    if sender not in neighbors:
        print(f"Ignored message from unknown router {sender}")
        return

    cost_to_sender = neighbors[sender][2]
    updated = False

    print(f"\n Processing update from {sender}...")

    with lock:
        for dest, info in sender_table.items():
            if dest == ROUTER_ID:
                continue

            new_cost = cost_to_sender + info["cost"]

            print(f"\n➡ Checking route to {dest} via {sender}")
            print(f"   Cost to {sender}: {cost_to_sender}")
            print(f"   {sender}'s cost to {dest}: {info['cost']}")
            print(f"   ➜ New calculated cost: {new_cost}")

            if dest not in routing_table:
                print(f"   ➕ New route discovered!")
                routing_table[dest] = {
                    "cost": new_cost,
                    "next_hop": sender
                }
                updated = True

            elif new_cost < routing_table[dest]["cost"]:
                print(f"   Better route found! Updating...")
                routing_table[dest] = {
                    "cost": new_cost,
                    "next_hop": sender
                }
                updated = True
            else:
                print(f"   No improvement.")

    if updated:
        last_update_time = time.time()
        print("\n Routing table updated!")
        print_table()
    else:
        print("\nℹ No changes to routing table.")

# ==============================
# the function prints the routing table information
# ==============================
def print_table():
    print(f"\n Router {ROUTER_ID} Routing Table")
    print("Destination | Cost | Next Hop")
    print("--------------------------------")

    for dest in sorted(routing_table):
        entry = routing_table[dest]
        print(f"{dest:^11} | {entry['cost']:^4} | {entry['next_hop']:^8}")

# ==============================
# the function monitors the convergence time and the routing table information
# what it means is as the convergance table is finished for very router the processing stop there and prints the convergance routing table
# ==============================
def monitor_convergence():
    global converged

    while True:
        time.sleep(2)

        if not converged and (time.time() - last_update_time > CONVERGENCE_TIMEOUT):
            converged = True

            print("\n==============================")
            print(f" Router {ROUTER_ID} CONVERGED ")
            print("==============================")

            print_table()

# ==============================
# START of program
# ==============================
print(f"\n Router {ROUTER_ID} started on port {PORT}")
print("Neighbors:", neighbors)

print_table()

threading.Thread(target=receive_updates, daemon=True).start()
threading.Thread(target=send_updates, daemon=True).start()
threading.Thread(target=monitor_convergence, daemon=True).start()

while True:
    time.sleep(1)
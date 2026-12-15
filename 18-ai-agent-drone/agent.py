"""The agent loop: think, act, observe, and repeat until the mission is done.

    1. We give the model the mission.
    2. The model answers with some text and maybe tool calls.
    3. We run the tools and send the results (and photos) back.
    4. Repeat. When the model stops asking for tools, the mission is done.
"""
SYSTEM = ("You are the pilot of a small drone with a down-looking camera. "
          "Use the tools to complete the mission. "
          "Positions are in meters from home: north, east, and height above the ground. "
          "Before each tool call, say in one short sentence what you are doing and why. "
          "When the mission is done, give a one-sentence report.")


def run_agent(brain, drone, mission, max_steps=25, log=print):
    reply = brain.ask(mission)
    for step in range(max_steps):
        if reply.text:
            log(f"[think] {reply.text.strip()}")
        if not reply.calls:  # no more tools: the model says it is done
            return reply.text
        results = []
        for call in reply.calls:
            log(f"[act]   {call.name}({call.args})")
            text, photo = drone.run(call.name, call.args)
            log(f"[see]   {text}")
            results.append((call, text, photo))
        reply = brain.send_results(results)
    return "Stopped: too many steps."

AGENTS = [
    {
        "agent_id": 1,
        "name": "Food Agent",
        "description": "Specializes in restaurants, food services, cooking, dining experiences and food delivery platforms.",
        "interests": ["restaurants", "food delivery", "cooking"]
    },
    {
        "agent_id": 2,
        "name": "Finance Agent",
        "description": "Specializes in banking, digital payments, financial services, investments and personal finance.",
        "interests": ["banking", "investments", "payments"]
    },
    {
        "agent_id": 3,
        "name": "EV Agent",
        "description": "Specializes in electric vehicles, automotive technology, battery systems and charging infrastructure.",
        "interests": ["electric vehicles", "batteries", "automotive"]
    },
    {
        "agent_id": 4,
        "name": "Healthcare Agent",
        "description": "Specializes in hospitals, patient care, medical technology, healthcare services and medicine.",
        "interests": ["healthcare", "medicine", "fitness"]
    },
    {
        "agent_id": 5,
        "name": "Software Agent",
        "description": "Specializes in software development, programming, APIs, machine learning and artificial intelligence.",
        "interests": ["software", "programming", "artificial intelligence"]
    }
]


EVALUATION_DATASET = [
    {
        "post": "Restaurants are offering exciting food delivery discounts this weekend.",
        "agents": AGENTS,
        "relevant_agent_ids": {1}
    },
    {
        "post": "Electric cars need better battery technology and faster charging infrastructure.",
        "agents": AGENTS,
        "relevant_agent_ids": {3}
    },
    {
        "post": "Banks are introducing new digital payment systems and investment services.",
        "agents": AGENTS,
        "relevant_agent_ids": {2}
    },
    {
        "post": "Hospitals are adopting better medical technology to improve patient care.",
        "agents": AGENTS,
        "relevant_agent_ids": {4, 5}
    },
    {
        "post": "Developers are building applications using Python, APIs and machine learning.",
        "agents": AGENTS,
        "relevant_agent_ids": {5}
    }
]

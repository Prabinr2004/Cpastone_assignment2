"""Character action tools for RPG DM Tools."""

from typing import Dict, Any
from utils.state import (
    ensure_session_exists,
    get_session_path,
    read_json,
    write_json,
)


def rest_character(session_id: str, character_name: str) -> Dict[str, Any]:
    """
    Rest and recover health.
    
    Use this when the character takes a rest, sleep, or recovers at an inn.
    Restores HP up to the character's maximum HP.
    
    Args:
        session_id: The game session identifier
        character_name: Name of the character to rest
    
    Returns:
        Dictionary with rest result including:
        - previous_hp: HP before resting
        - hp_recovered: Amount of HP recovered
        - current_hp: HP after resting
        - description: Narrative description of the rest
    """
    if not ensure_session_exists(session_id):
        return {
            "success": False,
            "error": f"Session '{session_id}' does not exist",
            "hint": "Create a session first with create_session"
        }
    
    character_path = get_session_path(session_id) / "characters" / f"{character_name}.json"
    character = read_json(character_path)
    
    if character is None:
        return {
            "success": False,
            "error": f"Character '{character_name}' not found",
            "hint": "Check the character name"
        }
    
    previous_hp = character["stats"]["hp"]
    max_hp = character["stats"]["max_hp"]
    
    # Restore HP to maximum
    hp_recovered = max_hp - previous_hp
    character["stats"]["hp"] = max_hp
    
    write_json(character_path, character)
    
    return {
        "success": True,
        "previous_hp": previous_hp,
        "hp_recovered": hp_recovered,
        "current_hp": character["stats"]["hp"],
        "description": f"{character_name} rested and recovered {hp_recovered} HP! Now at {character['stats']['hp']}/{max_hp} HP."
    }


def talk_to_npc(session_id: str, npc_name: str) -> Dict[str, Any]:
    """
    Have a conversation with an NPC.
    
    Use this when the character wants to talk to a non-player character.
    Provides the NPC's personality, knowledge, and dialogue starter.
    
    Args:
        session_id: The game session identifier
        npc_name: Name or type of NPC to talk to (e.g., "marta_innkeeper", "tobias_blacksmith")
    
    Returns:
        Dictionary with NPC information including:
        - npc_name: The NPC's name
        - role: Their position/role
        - personality: Their personality traits
        - dialogue: A conversation starter
        - topics: Things they know about
    """
    from tools.lore import lookup_npc as _lookup_npc
    
    # Use the existing NPC lookup tool
    npc_data = _lookup_npc(npc_name)
    
    if not npc_data.get("success", True):
        return npc_data
    
    # Format for conversation
    return {
        "success": True,
        "npc_name": npc_data.get("name", npc_name),
        "role": npc_data.get("role", "Unknown"),
        "description": npc_data.get("description", "A mysterious figure"),
        "personality": npc_data.get("personality", "Neutral"),
        "topics_known": npc_data.get("knows_about", []),
        "conversation_starter": f"You approach {npc_data.get('name', npc_name)}. They look at you and say: 'What brings you here?'",
        "hint": f"You can ask {npc_data.get('name', npc_name)} about: {', '.join(npc_data.get('knows_about', []))}"
    }

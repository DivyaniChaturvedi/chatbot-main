import os
import re
import json
import random
import logging
from datetime import datetime

# Enable ANSI escape sequences on Windows consoles if possible
if os.name == 'nt':
    os.system('color')

# ANSI Color Codes for beautiful terminal styling
COLOR_SYSTEM = "\033[95m"  # Magenta
COLOR_BOT = "\033[96m"     # Cyan
COLOR_USER = "\033[92m"    # Green
COLOR_DIM = "\033[90m"     # Dark Grey
COLOR_RESET = "\033[0m"

# Get current script directory to resolve absolute paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(SCRIPT_DIR, "rules.json")
LOG_PATH = os.path.join(SCRIPT_DIR, "conversation.log")

# Configure Logging
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8"
)

def load_rules(file_path):
    """Loads and compiles rules from the rules JSON file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Compile patterns for efficiency and validation
        compiled_intents = []
        for item in data.get("intents", []):
            compiled_patterns = []
            for pattern in item.get("patterns", []):
                try:
                    compiled_patterns.append(re.compile(pattern))
                except re.error as e:
                    print(f"{COLOR_SYSTEM}System Warning: Failed to compile pattern '{pattern}': {e}{COLOR_RESET}")
            
            compiled_intents.append({
                "intent": item["intent"],
                "patterns": compiled_patterns,
                "responses": item.get("responses", [])
            })
        
        data["compiled_intents"] = compiled_intents
        return data
    except FileNotFoundError:
        print(f"{COLOR_SYSTEM}System Error: '{file_path}' not found.{COLOR_RESET}")
        return None
    except json.JSONDecodeError as e:
        print(f"{COLOR_SYSTEM}System Error: Failed to parse JSON rules: {e}{COLOR_RESET}")
        return None

def find_intent_match(user_input, intents):
    """Matches user input against defined intents using regex."""
    for item in intents:
        for pattern in item["patterns"]:
            if pattern.search(user_input):
                return item["intent"], random.choice(item["responses"])
    return None, None

def find_kb_match(user_input, knowledge_base):
    """Finds the best matching entry from the knowledge base using keyword overlaps."""
    user_input_lower = user_input.lower()
    input_tokens = set(re.findall(r'\w+', user_input_lower))
    
    best_match = None
    max_score = 0
    
    for entry in knowledge_base:
        score = 0
        # Check phrase matches first (high weight)
        for kw in entry.get("keywords", []):
            kw_lower = kw.lower()
            if kw_lower in user_input_lower:
                # Weight by number of words in keyword phrase
                score += len(kw_lower.split()) * 3
            else:
                # Check individual token overlap
                kw_tokens = set(re.findall(r'\w+', kw_lower))
                overlap = input_tokens.intersection(kw_tokens)
                score += len(overlap)
        
        if score > max_score:
            max_score = score
            best_match = entry
            
    # Require a minimum match score to avoid irrelevant answers
    if max_score >= 2:
        return best_match["question"], best_match["answer"]
    return None, None

def main():
    rules_data = load_rules(RULES_PATH)
    if not rules_data:
        print(f"{COLOR_SYSTEM}Could not load chatbot rules. Exiting.{COLOR_RESET}")
        return

    # Print beautiful greeting card
    print(f"{COLOR_BOT}=================================================={COLOR_RESET}")
    print(f"{COLOR_BOT}             RuleBot - Conversational Bot          {COLOR_RESET}")
    print(f"{COLOR_BOT}=================================================={COLOR_RESET}")
    print(f"{COLOR_SYSTEM}System: Chatbot loaded successfully.{COLOR_RESET}")
    print(f"{COLOR_SYSTEM}System: Logs are being written to {LOG_PATH}{COLOR_RESET}")
    print(f"{COLOR_SYSTEM}System: Type '/exit' or 'bye' to quit, 'help' for info.{COLOR_RESET}")
    print(f"{COLOR_BOT}=================================================={COLOR_RESET}\n")

    # Log session start
    logging.info("--- CHAT SESSION STARTED ---")

    # Start loop
    while True:
        try:
            # Get user input
            user_input = input(f"{COLOR_USER}You: {COLOR_RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{COLOR_BOT}Bot: Goodbye! Have a great day!{COLOR_RESET}")
            logging.info("USER: [Interrupted/EOF]")
            logging.info("BOT: Goodbye! Have a great day!")
            logging.info("--- CHAT SESSION ENDED ---")
            break

        if not user_input:
            continue

        # Log User input
        logging.info(f"USER: {user_input}")

        # Check explicit exit triggers
        if user_input.lower() in ['/exit', '/quit']:
            goodbye_responses = ["Goodbye! Have a great day!", "Bye! Feel free to chat again anytime.", "See you later! Happy coding!"]
            bot_response = random.choice(goodbye_responses)
            print(f"{COLOR_BOT}Bot: {bot_response}{COLOR_RESET}")
            logging.info(f"BOT: {bot_response}")
            logging.info("--- CHAT SESSION ENDED ---")
            break

        # Process input
        # 1. Intent match
        intent, bot_response = find_intent_match(user_input, rules_data["compiled_intents"])
        
        # 2. Knowledge Base match (if no intent matched)
        kb_question = None
        if not bot_response:
            kb_question, bot_response = find_kb_match(user_input, rules_data.get("knowledge_base", []))
            if bot_response:
                intent = "knowledge_base"

        # 3. Default fallback
        if not bot_response:
            intent = "default_fallback"
            bot_response = random.choice(rules_data.get("default_responses", ["I'm not sure I understand."]))

        # Format variables in response if any (e.g. {time})
        current_time = datetime.now().strftime("%H:%M")
        bot_response = bot_response.format(time=current_time)

        # Print Bot response
        if intent == "knowledge_base" and kb_question:
            print(f"{COLOR_DIM}[Domain Q: {kb_question}]{COLOR_RESET}")
        print(f"{COLOR_BOT}Bot: {bot_response}{COLOR_RESET}\n")

        # Log Bot response
        logging.info(f"BOT ({intent}): {bot_response}")

        # If goodbye intent was matched, exit gracefully
        if intent == "goodbye":
            logging.info("--- CHAT SESSION ENDED ---")
            break

if __name__ == "__main__":
    main()

def get_sheaware_response(user_text: str):
    """
    Detects harassment / abuse situations and returns:
    - Relevant BNS section
    - 1–2 line simple explanation
    - Advice for the woman
    """

    text = user_text.lower()

    #----------------Police refusal sections-------------------------
    if any(x in text for x in [
        "refuse", "refused", "not taking", "denied", "jurisdiction",
        "sent back", "not registering", "didn't take", "dont take"
    ]):
        return {
            "section": "BNSS Section 173 – Zero FIR",
            "explanation": "Police must register a complaint/FIR regardless of jurisdiction.",
            "advice": (
                "You can file a Zero FIR at ANY police station. If refused, escalate to senior officers "
                "or file online on women’s safety/grievance portals."
            )
        }

    #--------------Police delay or ignoring the complaint--------------------
    if any(x in text for x in ["delayed", "delay", "ignored", "not responding", "not replying"]):
        return {
            "section": "BNSS Section 173 – Police Delay",
            "explanation": "Police must act without unnecessary delay under BNSS rules.",
            "advice": (
                "If police delay or ignore your complaint, you can approach the Magistrate directly or "
                "file a complaint through Women Commission portals."
            )
        }

    #----------------Sexual harassment, touch, molestation for woman-----------------
    if any(x in text for x in [
        "touch", "molest", "inappropriately", "private part", "sexual",
        "harass", "harassment", "vulgar", "message", "photo", "stare",
        "eve tease", "misbehave"
    ]):
        return {
            "section": "BNS Section 73 – Sexual Harassment",
            "explanation": "Sexual harassment (physical or verbal) is punishable under BNS 73.",
            "advice": "You can file a complaint at any police station or call Women Helpline 1091 immediately."
        }

    #---------------Threats, blackmail----------------------
    if any(x in text for x in ["blackmail", "threat", "reputation", "kill", "harm", "destroy"]):
        return {
            "section": "BNS Section 141 – Criminal Intimidation",
            "explanation": "Threats or blackmailing are punishable under BNS 141.",
            "advice": "Save proof like chats/screenshots and report to police or cyber cell."
        }

    #-----------Online abuse, cyber harassment------------
    if any(x in text for x in [
        "instagram", "whatsapp", "facebook", "online", "cyber",
        "dm", "chat", "social media", "morph", "edited photo"
    ]):
        return {
            "section": "BNS Section 74 – Cyber Harassment / Stalking",
            "explanation": "Online stalking, obscene messages, or morphing photos are punishable under BNS 74.",
            "advice": "Take screenshots and report on the National Cyber Crime Portal immediately."
        }

    #--------------------Default response(no keyword match)------------------------
    return {
        "section": "No exact legal match found",
        "explanation": "The description does not match a specific BNS category.",
        "advice": "Please share more details. You can always file a Zero FIR at any police station."
    }

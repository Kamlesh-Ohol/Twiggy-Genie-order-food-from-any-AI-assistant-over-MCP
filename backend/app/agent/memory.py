from .constraints import extract_constraints


class ConversationMemory:

    def __init__(self):
        self.constraints = {}
        self.recommendations = []

        self.confirmation_id = None
        self.awaiting_second_confirmation = False
        self.last_order_id = None
        self.pending_action = None
        self.pending_options = []

    def clear_pending_action(self):
        self.pending_action = None
        self.pending_options = []

    def update_constraints(self, message):

        new_constraints = extract_constraints(message)

        # Preserve previously mentioned allergens
        if "avoid" in new_constraints:

            existing = set(self.constraints.get("avoid", []))
            incoming = set(new_constraints["avoid"])

            new_constraints["avoid"] = sorted(
                existing | incoming
            )

        # Update only newly mentioned constraints
        self.constraints.update(new_constraints)

        # Previous recommendations may now be outdated
        self.recommendations = []

        return self.constraints.copy()

    def save_recommendations(self, dishes):
        self.recommendations = list(dishes)

    def get_recommendation(self, position):

        if 1 <= position <= len(self.recommendations):
            return self.recommendations[position - 1]

        return None

    def clear_confirmation(self):
        self.confirmation_id = None
        self.awaiting_second_confirmation = False
    def reset(self):
        self.constraints.clear()
        self.recommendations.clear()
        self.clear_confirmation()
        self.clear_pending_action()
        self.last_order_id = None
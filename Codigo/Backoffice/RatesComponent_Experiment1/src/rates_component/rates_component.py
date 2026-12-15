from copy import deepcopy


class MockRatesModel:

    def __init__(self):
        self.rates = {
            1: {
                "id": 1,
                "user_id": 101,
                "company_id": 201,
                "dimensions": {
                    "carbon_footprint": 2,
                    "energy_efficiency": 4,
                    "water_consumption": 3,
                    "waste_management": 5,
                    "social_responsibility": 4
                },
                "comment": "Buena gestión de residuos.",
                "status": "pending"
            },
            2: {
                "id": 2,
                "user_id": 102,
                "company_id": 202,
                "dimensions": {
                    "carbon_footprint": 1,
                    "energy_efficiency": 2,
                    "water_consumption": 2,
                    "waste_management": 1,
                    "social_responsibility": 2
                },
                "comment": "La empresa debería mejorar.",
                "status": "pending"
            }
        }

    def get_all_rates(self):
        return deepcopy(list(self.rates.values()))

    def get_rate_by_id(self, rate_id):
        return deepcopy(self.rates.get(rate_id))

    def update_rate_status(self, rate_id, status):
        if rate_id not in self.rates:
            return False

        self.rates[rate_id]["status"] = status
        return True


class RatesComponent:

    def __init__(self, model):
        self.model = model

    def get_rates(self):
        return self.model.get_all_rates()

    def get_rate_by_id(self, rate_id):
        return self.model.get_rate_by_id(rate_id)

    def get_pending_rates(self):
        return [
            rate for rate in self.model.get_all_rates()
            if rate["status"] == "pending"
        ]

    def review_rate(self, rate_id):
        rate = self.model.get_rate_by_id(rate_id)

        if rate is None:
            return False

        if rate["status"] != "pending":
            return False

        return self.model.update_rate_status(
            rate_id, "reviewed"
        )

    def discard_rate(self, rate_id):
        rate = self.model.get_rate_by_id(rate_id)

        if rate is None:
            return False

        if rate["status"] == "discarded":
            return False

        return self.model.update_rate_status(
            rate_id, "discarded"
        )
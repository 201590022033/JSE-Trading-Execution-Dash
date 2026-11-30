"""Offline manual ALMI paper-fill worksheet for Project B."""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request
from project_b_costs import provisional_ost_schedule, transition_cost

paper_workspace = Blueprint("project_b_paper", __name__)


@paper_workspace.route("/project-b/paper", methods=["GET", "POST"])
def paper_fill():
    result = error = None
    if request.method == "POST":
        try:
            data = request.form
            side = {"long": 1, "short": -1}[data["side"]]
            quantity = int(data["quantity"])
            entry, exit_price = (Decimal(data[key]) for key in ("entry", "exit"))
            if not 1 <= quantity <= 100000 or any(
                not price.is_finite() or not Decimal("0") < price <= 10000000
                for price in (entry, exit_price)
            ):
                raise ValueError
            schedule = provisional_ost_schedule("ALMI_DEC26")
            legs = (transition_cost(schedule, 0, quantity, float(entry)),
                    transition_cost(schedule, quantity, 0, float(exit_price)))
            result = dict(gross=side * quantity * (exit_price - entry),
                          brokerage=sum(leg.known_subtotal for leg in legs))
        except (KeyError, ValueError, InvalidOperation):
            error = "Enter a direction, whole contracts and positive paper fill prices within the displayed limits."
    return render_template("project_b_paper.html", result=result, error=error), 422 if error else 200

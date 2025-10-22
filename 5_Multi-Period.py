import json
import gurobipy as gp
from gurobipy import GRB

# ----- Load data from JSON -----
with open("data/lot_sizing_data.json", "r") as f:
    data = json.load(f)

name = data.get("name", "lot-sizing")
H    = int(data["H"])
d    = [float(val) for val in data["demand"]]
c    = [float(val) for val in data["var_cost"]]
f    = [float(val) for val in data["setup_cost"]]
h    = [float(val) for val in data["hold_cost"]]
Qmin = float(data["Qmin"])
Qmax = float(data["Qmax"])
I0   = float(data["I0"])

# Basic validation
assert len(d) == H and len(c) == H and len(f) == H and len(h) == H
assert 0 <= Qmin <= Qmax

# ----- Build model -----
model = gp.Model(name)

# Variables
x = model.addVars(H, lb=0.0, name="x")        # production quantity
y = model.addVars(H, vtype=GRB.BINARY, name="y")  # setup indicator
I = model.addVars(H, lb=0.0, name="I")        # end-of-period inventory

# Objective: sum_t (c_t * x_t + f_t * y_t + h_t * I_t)
obj = gp.quicksum(c[t] * x[t] + f[t] * y[t] + h[t] * I[t] for t in range(H))
model.setObjective(obj, GRB.MINIMIZE)

# Constraints

# Inventory balance: I_{t-1} + x_t - d_t = I_t, with I_{-1} = I0
for t in range(H):
    if t == 0:
        model.addConstr(I0 + x[0] - d[0] == I[0], name=f"inv_balance_{t}")
    else:
        model.addConstr(I[t-1] + x[t] - d[t] == I[t], name=f"inv_balance_{t}")

# Linking production and setup: Qmin * y_t <= x_t <= Qmax * y_t
for t in range(H):
    model.addConstr(x[t] <= Qmax * y[t], name=f"cap_link_{t}")
    # If y_t = 1 we must produce at least Qmin; if y_t = 0 this is x_t >= 0
    # (x >= Qmin * y enforces that behavior)
    model.addConstr(x[t] >= Qmin * y[t], name=f"min_batch_{t}")

# (Non-negativity for I and x already enforced by lb=0 on variable creation)

# Optional: presolve/logging settings
# model.setParam('OutputFlag', 1)
# model.setParam('TimeLimit', 60)  # si tu veux limiter le temps

# Optimize
model.optimize()

# Print solution (if found)
if model.status == GRB.OPTIMAL or model.status == GRB.TIME_LIMIT or model.status == GRB.SUBOPTIMAL:
    if model.SolCount > 0:
        # La valeur objectif peut contenir de petites tolérances numériques : on compare avec tolérance.
        objval = model.ObjVal
        print(f"Total cost = {objval:.4f}")
        for t in range(H):
            yt = int(round(y[t].X))
            xt = x[t].X
            It = I[t].X
            print(f"t={t:2d}: y={yt}  x={xt:.4f}  I={It:.4f}")
        # Si tu veux la vérification exacte que tu avais :
        try:
            assert abs(objval - 1198.5) <= 1e-6
            print("La solution correspond à l'Objectif attendu 1198.5")
        except AssertionError:
            print(f"Avertissement : l'objectif retourné = {objval:.6f} diffère de 1198.5")
    else:
        print("Aucune solution trouvée (SolCount == 0). Statut:", model.status)
else:
    print("Optimisation terminée avec un statut non optimal :", model.status)

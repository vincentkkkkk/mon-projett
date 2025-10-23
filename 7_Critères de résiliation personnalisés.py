from functools import partial
import time
import gurobipy as gp
from gurobipy import GRB

class CallbackData:
    def __init__(self):
        self.first_solution_time = None
        self.last_gap_change_time = None
        self.last_gap = GRB.INFINITY

def callback(model, where, *, cbdata):
    if where != GRB.Callback.MIP:
        return
          
    sol_count = model.cbGet(GRB.Callback.MIP_SOLCNT)
    if sol_count == 0:
        # Aucune solution trouvée pour le moment
        return

    # Récupérer le gap actuel
    current_gap = model.cbGet(GRB.Callback.MIP_GAP)

    # Enregistrer le moment de la première solution
    if cbdata.first_solution_time is None:
        cbdata.first_solution_time = time.time()
        cbdata.last_gap_change_time = cbdata.first_solution_time
        cbdata.last_gap = current_gap
        return

    # Vérifier si le gap a suffisamment changé
    if abs(cbdata.last_gap - current_gap) > 1e-4:
        cbdata.last_gap = current_gap
        cbdata.last_gap_change_time = time.time()

    # Terminer si le gap n'a pas changé de plus de epsilon pendant plus de 15 secondes
    if time.time() - cbdata.last_gap_change_time > 15:
        print(f"Terminating optimization: MIP gap stable at {current_gap}")
        model.terminate()


# Charger le modèle
with gp.read("data/mkp.mps") as model:

    # Supposons que le modèle a des variables x1, x2, ... xn
    # et que tu veux créer une variable linéaire "volume" pour représenter ton objectif non linéaire
    # Ici, on crée une variable continue pour le volume
    volume = model.addVar(lb=0, name="volume")

    # Exemple : on approxime l'objectif non linéaire comme combinaison linéaire
    # Ajuste selon tes variables existantes dans le modèle
    # Supposons que le modèle ait des variables binaires x[i]
    x = model.getVars()  # récupère toutes les variables
    coeffs = [1.0] * len(x)  # mettre ici les coefficients réels pour approximer ton volume

    # Ajouter une contrainte qui force volume = combinaison linéaire des x
    model.addConstr(volume == gp.quicksum(coeffs[i]*x[i] for i in range(len(x))), name="volume_linearization")

    # Mettre volume comme objectif
    model.setObjective(volume, GRB.MAXIMIZE)

    # Préparer le callback
    callback_data = CallbackData()
    callback_func = partial(callback, cbdata=callback_data)

    # Optimiser
    model.optimize(callback_func)

    # Afficher la solution
    if model.SolCount > 0:
        print("Optimal/Best solution found:")
        for v in model.getVars():
            print(f"{v.VarName} = {v.X}")
        print(f"Objective value = {model.ObjVal}")

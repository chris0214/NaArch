"""Fit the six photo camera parameters with a soft prior on dimensions that are NOT
known from the text. Report only; never write the Houdini parameter defaults."""
from projection import solve,fit,errors
from survey import Grid,defaults

def calibrate():
    base=defaults()
    initial=dict(clearance=(4.41,.09),over=(1.96,.13),inset=(.87,.15),
                 eaves=(5.88,.11),ridge=(12.1,.28),lift=(.63,.10),chi=(1.32,.12))
    def hypothesis(params):
        return Grid(dict(base,**dict(zip(initial,params[6:]))))
    def residual(params):
        prior=[6*(v-m)/s for v,(m,s) in zip(params[6:],initial.values())]
        return errors(params[:6],hypothesis(params))+prior
    params=solve(fit(Grid(base))+[m for m,s in initial.values()],residual)
    print(dict(zip(initial,params[6:])))
    print(params[:6])

if __name__=='__main__': calibrate()

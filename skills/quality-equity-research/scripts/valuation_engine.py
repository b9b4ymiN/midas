"""Deterministic valuation arithmetic. No model applicability or investment judgment."""
import math
from financial_engine import finite, positive


def margin_of_safety(price, fair_value):
    return 1-positive(price)/positive(fair_value)


def upside(price, fair_value):
    return positive(fair_value)/positive(price)-1


def entry_price(fair_value, mos):
    finite(mos)
    if not 0<=mos<1: raise ValueError('MOS must be in [0,1)')
    return positive(fair_value)*(1-mos)


def wacc(equity_weight, debt_weight, cost_equity, cost_debt_after_tax):
    finite(equity_weight,debt_weight,cost_equity,cost_debt_after_tax)
    if min(equity_weight,debt_weight)<0 or not math.isclose(equity_weight+debt_weight,1,abs_tol=1e-9): raise ValueError('invalid capital weights')
    return equity_weight*cost_equity+debt_weight*cost_debt_after_tax


def terminal_fcff(next_nopat, growth, incremental_roic):
    finite(next_nopat,growth,incremental_roic)
    if not 0<=growth<incremental_roic or next_nopat<=0: raise ValueError('unsupported steady-state growth/return')
    return next_nopat*(1-growth/incremental_roic)


def dcf(cash_flows, discount_rate, terminal_growth, terminal_cash_flow, equity_adjustment=0, shares=1):
    finite(discount_rate,terminal_growth,terminal_cash_flow,equity_adjustment,*cash_flows)
    if not cash_flows or discount_rate<=max(terminal_growth,0) or terminal_growth<=-1: raise ValueError('invalid discount/terminal growth')
    if terminal_cash_flow<0: raise ValueError('negative perpetual cash flow unsupported')
    pv=sum(cf/(1+discount_rate)**i for i,cf in enumerate(cash_flows,1))
    tv=terminal_cash_flow/(discount_rate-terminal_growth)
    pv_tv=tv/(1+discount_rate)**len(cash_flows)
    ev=pv+pv_tv; equity=ev+equity_adjustment
    return {'pv_explicit':pv,'terminal_value':tv,'pv_terminal':pv_tv,'enterprise_or_equity_pv':ev,'equity_value':equity,'per_share':equity/positive(shares)}


def reverse_dcf(target, price_function, low, high, tolerance=1e-7, max_iter=200):
    """Bracketed bisection, one variable, caller must establish monotonicity/uniqueness."""
    finite(target,low,high,tolerance); positive(tolerance)
    if low>=high: raise ValueError('invalid bracket')
    def residual(x):
        y=price_function(x)-target; finite(y); return y
    a,b=residual(low),residual(high)
    if abs(a)<=tolerance: return low
    if abs(b)<=tolerance: return high
    if a*b>0: raise ValueError('target not bracketed')
    for _ in range(max_iter):
        mid=(low+high)/2; m=residual(mid)
        if abs(m)<=tolerance: return mid
        if a*m<0: high=mid
        else: low=mid; a=m
    raise ValueError('solver did not meet round-trip tolerance')


def scenario_return(price, exit_price, dividends, months):
    finite(price,exit_price,dividends,months)
    if exit_price<0 or dividends<0: raise ValueError('invalid proceeds')
    gross=(exit_price+dividends)/positive(price)
    return {'total_return':gross-1,'annualized_return':gross**(12/positive(months))-1}


def required_return_entry(exit_price, dividends, months, required_return):
    finite(exit_price,dividends,months,required_return)
    if required_return<=-1 or min(exit_price,dividends)<0: raise ValueError('invalid return/proceeds')
    # Simplified end-date dividend convention; for timed cash flows discount separately.
    return (exit_price+dividends)/(1+required_return)**(positive(months)/12)


def residual_income(book_value, residual_incomes, cost_equity, terminal_growth, terminal_ri):
    # For financials: signed residual income can be negative; book + PV of residual income.
    finite(book_value,cost_equity,terminal_growth,terminal_ri,*residual_incomes)
    if not residual_incomes or cost_equity<=max(0,terminal_growth): raise ValueError('invalid rates')
    return book_value+sum(v/(1+cost_equity)**i for i,v in enumerate(residual_incomes,1))+terminal_ri/(cost_equity-terminal_growth)/(1+cost_equity)**len(residual_incomes)


def reverse_growth_dcf(target, base_cash_flow, years, discount_rate, terminal_growth, equity_adjustment, shares, low, high):
    """Illustrative constant explicit FCFF growth model; terminal FCFF grows at terminal rate.
    Use a custom verified solver for operating-driver/NOPAT models, not this proxy.
    """
    positive(base_cash_flow)
    if isinstance(years,bool) or not isinstance(years,int) or years<1: raise ValueError('positive integer years required')
    def price(g):
        if g<=-1: raise ValueError('growth below -100%')
        flows=[base_cash_flow*(1+g)**i for i in range(1,years+1)]
        return dcf(flows,discount_rate,terminal_growth,flows[-1]*(1+terminal_growth),equity_adjustment,shares)['per_share']
    g=reverse_dcf(target,price,low,high)
    return {'implied_growth':g,'reproduced_price':price(g)}

"""Pure functions. Rates are decimals; money uses one consistent unit. No source verification."""
import math


def finite(*values):
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in values):
        raise ValueError('finite numeric inputs required')


def positive(x):
    finite(x)
    if x <= 0: raise ValueError('positive denominator required')
    return x


def ratio(n, d):
    finite(n, d)
    return n / positive(d)


def cagr(start, end, years):
    finite(start, end, years)
    if end < 0: raise ValueError('CAGR undefined for negative end')
    return (end / positive(start)) ** (1 / positive(years)) - 1


def nopat(ebit, tax):
    finite(ebit, tax)
    if not 0 <= tax <= 1: raise ValueError('tax rate outside [0,1]')
    return ebit * (1-tax)


def roic(nopat_value, opening_capital, closing_capital):
    return ratio(nopat_value, (positive(opening_capital)+positive(closing_capital))/2)


def incremental_roic(nopat_start, nopat_end, capital_start, capital_end):
    # Endpoints must be normalized and consistently defined. No claim about causality.
    finite(nopat_start, nopat_end, capital_start, capital_end)
    return ratio(nopat_end-nopat_start, capital_end-capital_start)


def ccc(revenue, cogs, avg_receivables, avg_inventory, avg_payables, days=365, purchases=None):
    finite(revenue,cogs,avg_receivables,avg_inventory,avg_payables,days)
    if min(avg_receivables,avg_inventory,avg_payables)<0: raise ValueError('negative balances')
    positive(days)
    dso=ratio(avg_receivables,revenue)*days
    dio=ratio(avg_inventory,cogs)*days
    dpo=ratio(avg_payables,cogs if purchases is None else purchases)*days
    return {'dso':dso,'dio':dio,'dpo':dpo,'ccc':dso+dio-dpo,'dpo_basis':'COGS_PROXY' if purchases is None else 'PURCHASES'}


def free_cash_flow(cfo, tangible_capex, intangible_capex):
    finite(cfo,tangible_capex,intangible_capex)
    if min(tangible_capex,intangible_capex)<0: raise ValueError('capex must be positive outflow magnitude')
    return cfo-tangible_capex-intangible_capex


def fcff(nopat_value, da, capex, delta_operating_wc, acquisitions=0, other_reinvestment=0):
    finite(nopat_value,da,capex,delta_operating_wc,acquisitions,other_reinvestment)
    if min(da,capex,acquisitions,other_reinvestment)<0: raise ValueError('outflows must be positive magnitudes')
    return nopat_value+da-capex-delta_operating_wc-acquisitions-other_reinvestment


def acquisition_bridge(ev, post_synergy_multiple, synergy):
    finite(ev,post_synergy_multiple,synergy)
    post=positive(ev)/positive(post_synergy_multiple)
    standalone=post-synergy
    return {'standalone_ebitda_implied':positive(standalone),'post_synergy_ebitda_implied':post,'standalone_multiple':ev/standalone,'standalone_ebitda_yield':standalone/ev,'post_synergy_ebitda_yield':post/ev}


def eps_bridge(earnings0, shares0, earnings1, shares1):
    old=ratio(earnings0,shares0); new=ratio(earnings1,shares1)
    earnings_effect=ratio(earnings1-earnings0,shares0)
    share_effect=new-ratio(earnings1,shares0)
    return {'start':old,'end':new,'earnings_effect':earnings_effect,'share_count_effect':share_effect}


def cash_flow_bridge(opening_cash, cfo, investing, financing, fx=0):
    finite(opening_cash,cfo,investing,financing,fx)
    return opening_cash+cfo+investing+financing+fx


def stress_path(rows):
    """Each row supplies operating FCFF before WC and actual closing WC; no repeated release."""
    out=[]
    for row in rows:
        opening=row['opening_wc']; closing=row['closing_wc']; base=row['pre_wc_fcff']
        finite(opening,closing,base)
        if out and not math.isclose(opening,out[-1]['closing_wc'],rel_tol=1e-9,abs_tol=1e-8):
            raise ValueError('working capital discontinuity')
        out.append({'closing_wc':closing,'wc_release':opening-closing,'fcff':base+opening-closing,'pre_wc_fcff':base})
    return out


def operating_model(opening, rows):
    """Reduced linked operating/financing schedule, not a complete GAAP 3-statement model.
    Explicit operating WC balances, PPE capex/depreciation and debt/cash/share bridges.
    Interest and taxes supplied explicitly; acquisitions separate from capex. Cash dividends
    and buybacks are positive cash outflows. Other acquisition assets/liabilities need a separate PPA.
    """
    prev=dict(opening); out=[]
    for r in rows:
        for k in ('revenue','ebit','tax_rate','da','capex','closing_wc','acquisitions','interest','debt_issued','debt_repaid','dividends','buybacks','buyback_price','shares_issued','equity_proceeds','other_cash'):
            finite(r[k])
        for k in ('cash','debt','wc','ppe','shares'): finite(prev[k])
        if not 0<=r['tax_rate']<=1 or min(r[k] for k in ('revenue','da','capex','acquisitions','interest','debt_issued','debt_repaid','dividends','buybacks','shares_issued','equity_proceeds'))<0: raise ValueError('invalid operating assumptions')
        n=nopat(r['ebit'],r['tax_rate']); dwc=r['closing_wc']-prev['wc']
        unlevered=fcff(n,r['da'],r['capex'],dwc,r['acquisitions'])
        ni=(r['ebit']-r['interest'])*(1-r['tax_rate'])
        levered=ni+r['da']-r['capex']-dwc-r['acquisitions']
        debt=prev['debt']+r['debt_issued']-r['debt_repaid']
        cash=prev['cash']+levered+r['debt_issued']-r['debt_repaid']-r['dividends']-r['buybacks']+r['equity_proceeds']+r['other_cash']
        shares=prev['shares']+r['shares_issued']-(r['buybacks']/positive(r['buyback_price']) if r['buybacks'] else 0)
        ppe=prev['ppe']+r['capex']-r['da']
        if min(debt,ppe)<0 or shares<=0: raise ValueError('negative debt/PPE or invalid shares')
        out.append({'revenue':r['revenue'],'nopat':n,'net_income':ni,'fcff':unlevered,'levered_cash_before_financing':levered,'delta_wc':dwc,'cash':cash,'funding_shortfall':max(0,-cash),'debt':debt,'wc':r['closing_wc'],'ppe':ppe,'shares':shares,'eps_end_share_proxy':ni/shares})
        prev=out[-1]
    return out

import io
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='MAIECC | Hotel Valuation Studio',page_icon='🏨',layout='wide')
st.markdown('''<style>.block-container{max-width:1450px;padding-top:1.1rem}div[data-testid="stMetric"]{background:#eff5f7;border:1px solid #cbdfe5;border-radius:12px;padding:12px}h1,h2,h3{color:#13384d}</style>''',unsafe_allow_html=True)
st.title('🏨 MAIECC | Hotel Valuation Studio')
st.caption('PREDICT. OPTIMIZE. DECIDE.  •  Capitalization  •  Operating DCF  •  Comparable Sales  •  AUD')
st.info('Demonstration model. All defaults and comparable transactions are hypothetical, not current market evidence.')

with st.sidebar:
    st.header('Hotel operating assumptions')
    name=st.text_input('Hotel name','Illustrative Queensland Resort')
    rooms=st.number_input('Available rooms',1,5000,300,step=10)
    occ=st.slider('Year 1 occupancy (%)',30.,98.,75.,.5)/100
    adr=st.number_input('Year 1 ADR (AUD)',min_value=1.,value=350.,step=5.)
    occ_change=st.slider('Annual occupancy change (percentage points)',-3.,3.,.5,.25)/100
    adr_growth=st.slider('ADR annual growth (%)',-5.,12.,3.,.5)/100
    fb_ratio=st.slider('F&B revenue as % of rooms revenue',0.,120.,50.,2.)/100
    other_ratio=st.slider('Other revenue as % of rooms revenue',0.,60.,15.,1.)/100
    fb_growth=st.slider('F&B spend/revenue premium growth (%)',-5.,10.,1.,.5)/100
    other_growth=st.slider('Other revenue premium growth (%)',-5.,10.,1.,.5)/100
    st.divider()
    st.header('Operating costs')
    rooms_cost=st.slider('Rooms non-payroll cost % rooms revenue',0.,35.,12.,1.)/100
    fb_cost=st.slider('F&B non-payroll cost % F&B revenue',0.,65.,32.,1.)/100
    other_cost=st.slider('Other department non-payroll cost %',0.,65.,22.,1.)/100
    payroll=st.slider('Payroll % total revenue (Year 1)',5.,55.,29.,.5)/100
    payroll_growth=st.slider('Payroll annual inflation (%)',-3.,12.,3.,.5)/100
    undistributed=st.slider('Undistributed non-payroll % revenue',0.,35.,13.,1.)/100
    operating_inflation=st.slider('Other operating cost inflation (%)',-3.,12.,2.5,.5)/100
    management=st.slider('Management fees % total revenue',0.,8.,2.,.25)/100
    property_cost=st.number_input('Year 1 property taxes, insurance & other fixed costs (AUD)',min_value=0.,value=2000000.,step=100000.)
    property_inflation=st.slider('Property cost inflation (%)',-3.,12.,2.5,.5)/100
    reserve=st.slider('FF&E reserve / recurring CAPEX % revenue',0.,12.,4.,.5)/100
    st.divider()
    st.header('Valuation parameters')
    cap_rate=st.slider('Going-in capitalization rate (%)',4.,16.,8.,.25)/100
    discount=st.slider('DCF discount rate (%)',5.,22.,11.,.5)/100
    exit_cap=st.slider('Exit capitalization rate (%)',4.,16.,8.5,.25)/100
    sale_cost=st.slider('Exit selling costs (%)',0.,5.,1.,.25)/100

# Separate payroll from non-payroll departmental and undistributed expenses to prevent double-counting.
def operating_forecast():
    rows=[]
    for t in range(1,12):
        occupancy=np.clip(occ+(t-1)*occ_change,0,1)
        rate=adr*(1+adr_growth)**(t-1)
        rooms_rev=rooms*365*occupancy*rate
        fb_rev=rooms_rev*fb_ratio*(1+fb_growth)**(t-1)
        other_rev=rooms_rev*other_ratio*(1+other_growth)**(t-1)
        revenue=rooms_rev+fb_rev+other_rev
        dept_nonpay=(rooms_rev*rooms_cost+fb_rev*fb_cost+other_rev*other_cost)*(1+operating_inflation)**(t-1)
        payroll_cost=(rooms*365*occ*adr*(1+fb_ratio+other_ratio))*payroll*(1+payroll_growth)**(t-1)
        undistributed_cost=revenue*undistributed*(1+operating_inflation)**(t-1)
        gop=revenue-dept_nonpay-payroll_cost-undistributed_cost
        fees=revenue*management
        fixed=property_cost*(1+property_inflation)**(t-1)
        noi=gop-fees-fixed
        ffe=revenue*reserve
        rows.append(dict(Year=t,Occupancy=occupancy,ADR=rate,Rooms_Revenue=rooms_rev,FB_Revenue=fb_rev,Other_Revenue=other_rev,Total_Revenue=revenue,Department_NonPayroll=dept_nonpay,Payroll=payroll_cost,Undistributed_NonPayroll=undistributed_cost,GOP=gop,Management_Fees=fees,Property_Costs=fixed,NOI=noi,FFE_Reserve=ffe,FCF=noi-ffe))
    return pd.DataFrame(rows)

forecast11=operating_forecast()
f=forecast11.iloc[:10].copy()
noi1=float(f.iloc[0].NOI)
cap_value=noi1/cap_rate
pv_fcf=float(sum(float(f.iloc[t-1].FCF)/(1+discount)**t for t in range(1,11)))
terminal_noi=float(forecast11.iloc[10].NOI)
terminal_gross=terminal_noi/exit_cap
pv_exit=terminal_gross*(1-sale_cost)/(1+discount)**10
dcf_value=pv_fcf+pv_exit

c1,c2,c3,c4=st.columns(4)
c1.metric('Year 1 total revenue',f'A${f.iloc[0].Total_Revenue/1e6:,.2f}M')
c2.metric('Year 1 GOP',f'A${f.iloc[0].GOP/1e6:,.2f}M')
c3.metric('Year 1 NOI',f'A${noi1/1e6:,.2f}M')
c4.metric('10-year DCF value',f'A${dcf_value/1e6:,.2f}M')

st.subheader('Three hotel valuation methodologies')
t1,t2,t3,t4=st.tabs(['1  Income capitalization','2  Detailed operating DCF','3  Comparable sales','4  Reconciliation & export'])
with t1:
    st.markdown('### Income capitalization')
    st.latex(r'\mathrm{Value}=\frac{\mathrm{Stabilized\ NOI}}{\mathrm{Cap\ Rate}}')
    st.caption('The model uses forecast Year 1 NOI as the proxy for stabilized NOI. Adjust operating inputs until Year 1 represents sustainable trading.')
    x,y,z=st.columns(3)
    x.metric('Year 1 NOI',f'A${noi1:,.0f}')
    y.metric('Capitalization rate',f'{cap_rate:.2%}')
    z.metric('Capitalization value',f'A${cap_value/1e6:,.2f}M')
    st.metric('Capitalization value per room',f'A${cap_value/rooms:,.0f}')
    caps=np.linspace(max(.02,cap_rate-.025),cap_rate+.025,11)
    st.plotly_chart(px.line(pd.DataFrame({'Cap rate':caps,'Value (AUD)':noi1/caps}),x='Cap rate',y='Value (AUD)',markers=True,title='Capitalization rate sensitivity'),width='stretch')
with t2:
    st.markdown('### Operating-driven 10-year DCF')
    st.caption('Occupancy and ADR drive rooms revenue. F&B and other revenue follow rooms revenue plus spending growth. Payroll is forecast separately from non-payroll costs. Management fees, property costs and FF&E reserve are then deducted.')
    x,y,z=st.columns(3)
    x.metric('PV of 10 years free cash flow',f'A${pv_fcf/1e6:,.2f}M')
    y.metric('PV of terminal sale proceeds',f'A${pv_exit/1e6:,.2f}M')
    z.metric('Unlevered DCF value',f'A${dcf_value/1e6:,.2f}M')
    st.plotly_chart(px.line(f,x='Year',y=['Total_Revenue','GOP','NOI','FCF'],markers=True,title='Hotel operating and cash-flow forecast'),width='stretch')
    st.plotly_chart(px.bar(f,x='Year',y=['Payroll','Department_NonPayroll','Undistributed_NonPayroll'],title='Operating expense structure'),width='stretch')
    st.dataframe(f.style.format({k:'{:,.0f}' for k in f.columns if k not in ['Year','Occupancy','ADR']}|{'Occupancy':'{:.1%}','ADR':'A${:,.2f}'}),hide_index=True,width='stretch')
    st.caption(f'Year 11 NOI A${terminal_noi:,.0f}; gross exit value A${terminal_gross:,.0f}; exit cap {exit_cap:.2%}; sale costs {sale_cost:.2%}.')
    sensitivity=[]
    for dr in [discount-.02,discount-.01,discount,discount+.01,discount+.02]:
        if dr<=0:continue
        row={'Discount rate':f'{dr:.1%}'}
        for cr in [exit_cap-.02,exit_cap-.01,exit_cap,exit_cap+.01,exit_cap+.02]:
            if cr<=0:continue
            row[f'{cr:.2%}']=sum(float(f.iloc[t-1].FCF)/(1+dr)**t for t in range(1,11))+terminal_noi/cr*(1-sale_cost)/(1+dr)**10
        sensitivity.append(row)
    st.markdown('#### DCF sensitivity: discount rate × exit cap rate')
    st.dataframe(pd.DataFrame(sensitivity).set_index('Discount rate').style.format('A${:,.0f}'),width='stretch')
with t3:
    st.markdown('### Comparable hotel sales')
    st.warning('The following three transactions are fictional placeholders. Replace them with verified transaction evidence before using the comparable-sales result.')
    comps=pd.DataFrame({'Property':['Illustrative Resort A','Illustrative Resort B','Illustrative Resort C','Illustrative Resort D','Illustrative Resort E'],'Sale price (AUD)':[145000000.,165000000.,128000000.,185000000.,210000000.],'Keys':[290,320,260,350,400],'Adjustment (%)':[0.,-5.,4.,-3.,2.]})
    upload=st.file_uploader('Optional: upload comparable-sales CSV',type='csv')
    if upload:
        try:
            candidate=pd.read_csv(upload)
            if not set(comps.columns).issubset(candidate.columns):raise ValueError('Required columns: '+', '.join(comps.columns))
            comps=candidate[list(comps.columns)]
        except Exception as e:st.error(f'Invalid CSV: {e}')
    edited=st.data_editor(comps,num_rows='dynamic',hide_index=True,width='stretch')
    valid=edited.copy()
    for col in ['Sale price (AUD)','Keys','Adjustment (%)']:valid[col]=pd.to_numeric(valid[col],errors='coerce')
    valid=valid.dropna(subset=['Sale price (AUD)','Keys','Adjustment (%)'])
    valid=valid[(valid['Sale price (AUD)']>0)&(valid.Keys>0)&valid['Adjustment (%)'].between(-90,200)].copy()
    if not valid.empty:
        valid['Price per key']=valid['Sale price (AUD)']/valid.Keys
        valid['Adjusted price per key']=valid['Price per key']*(1+valid['Adjustment (%)']/100)
        valid['Subject value']=valid['Adjusted price per key']*rooms
        comparable_value=float(valid['Subject value'].median())
        st.metric('Median adjusted comparable indication',f'A${comparable_value/1e6:,.2f}M')
        st.dataframe(valid.style.format({k:'A${:,.0f}' for k in ['Sale price (AUD)','Price per key','Adjusted price per key','Subject value']}),hide_index=True,width='stretch')
    else:
        comparable_value=None
        st.warning('Enter a valid sale price and room count for at least one comparable.')
with t4:
    st.markdown('### Reconciliation of valuation approaches')
    st.caption('Weights reflect your professional judgment. The comparable result is not market-grounded until you replace the fictional transactions.')
    a,b,c=st.columns(3)
    wc=a.number_input('Capitalization weight (%)',0,100,35)
    wd=b.number_input('DCF weight (%)',0,100,45)
    ws=c.number_input('Comparable sales weight (%)',0,100,20)
    indications={'Capitalization':cap_value,'DCF':dcf_value}
    weights={'Capitalization':wc,'DCF':wd,'Comparable sales':ws}
    if comparable_value is not None:indications['Comparable sales']=comparable_value
    total=sum(weights[k] for k in indications)
    if total:
        reconciled=sum(indications[k]*weights[k] for k in indications)/total
        st.metric('Indicative reconciled hotel value',f'A${reconciled/1e6:,.2f}M')
        st.metric('Value per key',f'A${reconciled/rooms:,.0f}')
        table=pd.DataFrame([{'Method':k,'Value (AUD)':v,'Normalized weight':weights[k]/total} for k,v in indications.items()])
        st.dataframe(table.style.format({'Value (AUD)':'A${:,.0f}','Normalized weight':'{:.1%}'}),hide_index=True,width='stretch')
        report=io.BytesIO()
        with pd.ExcelWriter(report,engine='openpyxl') as writer:
            pd.DataFrame([{'Hotel':name,'Rooms':rooms,'Year 1 NOI':noi1,'Cap value':cap_value,'DCF value':dcf_value,'Comparable value':comparable_value,'Reconciled value':reconciled}]).to_excel(writer,'Valuation summary',index=False)
            forecast11.to_excel(writer,'Operating forecast 11Y',index=False)
            valid.to_excel(writer,'Comparable sales',index=False)
        st.download_button('⬇ Download valuation workbook',report.getvalue(),'MAIECC_Hotel_Valuation.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    else:st.warning('Set at least one valuation weight above zero.')

st.warning('This is a simplified unlevered property valuation, not an independent appraisal. Payroll is modelled as a Year 1 revenue-based amount escalated annually, not from departmental staffing rosters. F&B and other revenue are linked to rooms revenue. Model assumes 365 operating days/year, omits financing, taxes, working capital, major one-off refurbishment, and acquisition costs. Validate NOI conventions, franchise/management contracts, reserve treatment, seasonality and market comparables.')
st.caption('© MAIECC Global | Predict. Optimize. Decide.')

import io
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='MAIECC Hotel Valuation Studio',page_icon='🏨',layout='wide')
st.title('🏨 MAIECC | Hotel Valuation Studio')
st.caption('Predict. Optimize. Decide. | AUD | Operating forecast, income capitalization, DCF and comparable sales')

COLS=['year','rooms','rooms_available','rooms_sold','rooms_revenue','fb_revenue','other_revenue','department_nonpayroll','payroll','undistributed_nonpayroll','management_fees','property_costs','ffe_reserve']
MONEY=['rooms_revenue','fb_revenue','other_revenue','department_nonpayroll','payroll','undistributed_nonpayroll','management_fees','property_costs','ffe_reserve']

def template():
    rows=[]
    for year,occ,adr in [(2023,.72,320),(2024,.75,340),(2025,.78,365)]:
        rooms=300; available=rooms*365; sold=round(available*occ); rr=sold*adr
        fb=rr*.50; other=rr*.15; rev=rr+fb+other
        rows.append([year,rooms,available,sold,round(rr),round(fb),round(other),round(rev*.19),round(rev*.29),round(rev*.13),round(rev*.02),2000000,round(rev*.04)])
    return pd.DataFrame(rows,columns=COLS)

def validate(file):
    df=pd.read_csv(file,encoding='utf-8-sig')
    df.columns=df.columns.str.strip().str.lower()
    missing=[c for c in COLS if c not in df]
    if missing:raise ValueError('Missing columns: '+', '.join(missing))
    df=df[COLS].copy()
    for c in COLS:df[c]=pd.to_numeric(df[c],errors='coerce')
    if df.isna().any().any() or not np.isfinite(df.to_numpy(dtype=float)).all():raise ValueError('All fields must contain valid numeric values, without currency symbols or commas.')
    if (df<0).any().any():raise ValueError('All amounts must be non-negative; expenses are entered as positive numbers.')
    if not (df.year==df.year.astype(int)).all() or df.year.duplicated().any():raise ValueError('Years must be unique whole numbers.')
    if (df.rooms<=0).any() or (df.rooms_available<=0).any() or (df.rooms_sold>df.rooms_available).any():raise ValueError('Rooms and available room nights must be positive; sold room nights cannot exceed available.')
    return df.sort_values('year').reset_index(drop=True)

def metrics(df):
    d=df.copy()
    d['revenue']=d[['rooms_revenue','fb_revenue','other_revenue']].sum(axis=1)
    d['gop']=d.revenue-d.department_nonpayroll-d.payroll-d.undistributed_nonpayroll
    d['noi']=d.gop-d.management_fees-d.property_costs
    d['fcf']=d.noi-d.ffe_reserve
    d['occupancy']=d.rooms_sold/d.rooms_available
    d['adr']=d.rooms_revenue/d.rooms_sold.replace(0,np.nan)
    return d

sample=template()
with st.sidebar:
    st.header('Historical operating data')
    upload=st.file_uploader('Upload annual operating CSV',type='csv')
    st.download_button('⬇ Download operating CSV template',sample.to_csv(index=False).encode(),'hotel_operating_template.csv','text/csv')
    use_history=st.checkbox('Use latest uploaded year as forecast base',value=True,disabled=upload is None)
try:
    history=metrics(validate(upload if upload is not None else io.BytesIO(sample.to_csv(index=False).encode())))
except (ValueError,UnicodeError,pd.errors.ParserError) as exc:
    st.error(f'CSV validation error: {exc}');st.stop()
base=history.iloc[-1]
with st.sidebar:
    st.header('Operating forecast assumptions')
    rooms=st.number_input('Rooms',1,5000,int(base.rooms) if use_history else 300)
    occ=st.slider('Year 1 occupancy %',30.,98.,float(base.occupancy*100) if use_history else 75.,.5)/100
    adr=st.number_input('Year 1 ADR (AUD)',min_value=1.,value=float(base.adr) if use_history and np.isfinite(base.adr) else 350.,step=5.)
    occ_growth=st.slider('Occupancy annual change (percentage points)',-3.,3.,.5,.25)/100
    adr_growth=st.slider('ADR annual growth %',-5.,12.,3.,.5)/100
    fb_ratio=st.slider('F&B / rooms revenue %',0.,120.,float(base.fb_revenue/base.rooms_revenue*100) if use_history and base.rooms_revenue>0 else 50.,1.)/100
    other_ratio=st.slider('Other / rooms revenue %',0.,60.,float(base.other_revenue/base.rooms_revenue*100) if use_history and base.rooms_revenue>0 else 15.,1.)/100
    fb_growth=st.slider('F&B spend premium growth %',-5.,10.,1.,.5)/100
    other_growth=st.slider('Other spend premium growth %',-5.,10.,1.,.5)/100
    st.header('Expense assumptions')
    revbase=float(base.revenue)
    dept_pct=st.slider('Department non-payroll % revenue',0.,50.,float(base.department_nonpayroll/revbase*100) if use_history and revbase else 19.,.5)/100
    payroll_pct=st.slider('Year 1 payroll % revenue',0.,60.,float(base.payroll/revbase*100) if use_history and revbase else 29.,.5)/100
    undis_pct=st.slider('Undistributed non-payroll % revenue',0.,40.,float(base.undistributed_nonpayroll/revbase*100) if use_history and revbase else 13.,.5)/100
    payroll_inflation=st.slider('Annual payroll inflation %',-3.,12.,4.5,.5)/100
    other_inflation=st.slider('Non-payroll inflation %',-3.,12.,2.5,.5)/100
    management_pct=st.slider('Management fees % revenue',0.,8.,float(base.management_fees/revbase*100) if use_history and revbase else 2.,.25)/100
    property_cost=st.number_input('Year 1 property costs AUD',min_value=0.,value=float(base.property_costs) if use_history else 2000000.,step=100000.)
    property_inflation=st.slider('Property cost inflation %',-3.,12.,2.5,.5)/100
    reserve_pct=st.slider('FF&E reserve % revenue',0.,12.,float(base.ffe_reserve/revbase*100) if use_history and revbase else 4.,.5)/100
    st.header('Valuation')
    cap=st.slider('Capitalization rate %',4.,16.,8.,.25)/100
    discount=st.slider('DCF discount rate %',5.,22.,11.,.5)/100
    exit_cap=st.slider('Exit cap rate %',4.,16.,8.5,.25)/100
    sale=st.slider('Exit selling costs %',0.,5.,1.,.25)/100

# The uploaded year's ratios anchor year 1; projections use explicit assumptions thereafter.
def forecast():
    rows=[]
    yr1_revenue=rooms*365*occ*adr*(1+fb_ratio+other_ratio)
    for t in range(1,12):
        occupancy=float(np.clip(occ+(t-1)*occ_growth,0,1))
        rate=adr*(1+adr_growth)**(t-1)
        rr=rooms*365*occupancy*rate
        fb=rr*fb_ratio*(1+fb_growth)**(t-1)
        other=rr*other_ratio*(1+other_growth)**(t-1)
        revenue=rr+fb+other
        dept=revenue*dept_pct*(1+other_inflation)**(t-1)
        payroll=yr1_revenue*payroll_pct*(1+payroll_inflation)**(t-1)
        undis=revenue*undis_pct*(1+other_inflation)**(t-1)
        gop=revenue-dept-payroll-undis
        fees=revenue*management_pct
        property_exp=property_cost*(1+property_inflation)**(t-1)
        noi=gop-fees-property_exp
        reserve=revenue*reserve_pct
        rows.append({'Year':t,'Occupancy':occupancy,'ADR':rate,'Rooms Revenue':rr,'F&B Revenue':fb,'Other Revenue':other,'Total Revenue':revenue,'Department Non-payroll':dept,'Payroll':payroll,'Undistributed Non-payroll':undis,'GOP':gop,'Management Fees':fees,'Property Costs':property_exp,'NOI':noi,'FF&E Reserve':reserve,'Free Cash Flow':noi-reserve})
    return pd.DataFrame(rows)

forecast11=forecast(); f=forecast11.iloc[:10].copy()
noi1=float(f.iloc[0]['NOI']); capitalized=noi1/cap
pv_fcf=float(sum(float(f.iloc[t-1]['Free Cash Flow'])/(1+discount)**t for t in range(1,11)))
terminal_noi=float(forecast11.iloc[10]['NOI']); pv_terminal=terminal_noi/exit_cap*(1-sale)/(1+discount)**10
dcf_value=pv_fcf+pv_terminal

if upload is None:st.info('Using fictional sample historical data. Upload your CSV to replace it and anchor the operating forecast to your latest year.')
else:st.success(f'Loaded {len(history)} historical years. Latest base year: {int(base.year)}.')

c1,c2,c3,c4=st.columns(4)
c1.metric('Year 1 Revenue',f'A${f.iloc[0]["Total Revenue"]/1e6:,.2f}M')
c2.metric('Year 1 GOP',f'A${f.iloc[0]["GOP"]/1e6:,.2f}M')
c3.metric('Year 1 NOI',f'A${noi1/1e6:,.2f}M')
c4.metric('10Y DCF Value',f'A${dcf_value/1e6:,.2f}M')

t1,t2,t3,t4=st.tabs(['Historical CSV analysis','Income capitalization','10-year operating DCF','Comparable sales & reconciliation'])
with t1:
    st.subheader('Historical operating performance')
    st.dataframe(history.style.format({c:'A${:,.0f}' for c in MONEY+['revenue','gop','noi','fcf']}|{'occupancy':'{:.1%}','adr':'A${:,.2f}'}),hide_index=True,width='stretch')
    st.plotly_chart(px.line(history,x='year',y=['revenue','gop','noi','fcf'],markers=True,title='Historical financial trends'),width='stretch')
    st.download_button('Download calculated historical P&L',history.to_csv(index=False).encode(),'hotel_historical_analysis.csv','text/csv')
with t2:
    st.subheader('Income capitalization')
    st.latex(r'\mathrm{Hotel\ Value}=\frac{\mathrm{Stabilized\ NOI}}{\mathrm{Cap\ Rate}}')
    st.metric('Indicated capitalization value',f'A${capitalized/1e6:,.2f}M')
    st.metric('Value per key',f'A${capitalized/rooms:,.0f}')
    st.caption('Uses Year 1 forecast NOI as a stabilized proxy. Ensure the hotel is stabilized and NOI and cap-rate definitions align.')
    rates=np.linspace(max(.02,cap-.025),cap+.025,11)
    st.plotly_chart(px.line(pd.DataFrame({'Cap rate':rates,'Value':noi1/rates}),x='Cap rate',y='Value',markers=True),width='stretch')
with t3:
    st.subheader('Detailed 10-year DCF')
    a,b,c=st.columns(3)
    a.metric('PV of operating FCF',f'A${pv_fcf/1e6:,.2f}M')
    b.metric('PV of terminal value',f'A${pv_terminal/1e6:,.2f}M')
    c.metric('Total DCF value',f'A${dcf_value/1e6:,.2f}M')
    st.plotly_chart(px.line(f,x='Year',y=['Total Revenue','GOP','NOI','Free Cash Flow'],markers=True),width='stretch')
    st.dataframe(f.style.format({col:'A${:,.0f}' for col in f.columns if col not in ['Year','Occupancy','ADR']}|{'Occupancy':'{:.1%}','ADR':'A${:,.2f}'}),hide_index=True,width='stretch')
    st.caption(f'Year 11 NOI A${terminal_noi:,.0f}; exit capitalization rate {exit_cap:.2%}; selling costs {sale:.2%}.')
    sensitivity=[]
    for r in [discount-.02,discount-.01,discount,discount+.01,discount+.02]:
        if r<=0:continue
        row={'Discount rate':f'{r:.1%}'}
        for cr in [exit_cap-.02,exit_cap-.01,exit_cap,exit_cap+.01,exit_cap+.02]:
            if cr>0:row[f'{cr:.2%}']=sum(float(f.iloc[t-1]['Free Cash Flow'])/(1+r)**t for t in range(1,11))+terminal_noi/cr*(1-sale)/(1+r)**10
        sensitivity.append(row)
    st.dataframe(pd.DataFrame(sensitivity).set_index('Discount rate').style.format('A${:,.0f}'),width='stretch')
with t4:
    st.subheader('Comparable sales')
    st.warning('Illustrative comparables below are fictional. Replace with verified market transactions before investment use.')
    comps=pd.DataFrame({'Property':[f'Illustrative Resort {x}' for x in 'ABCDE'],'Sale price (AUD)':[145000000,165000000,128000000,185000000,210000000],'Keys':[290,320,260,350,400],'Adjustment (%)':[0,-5,4,-3,2]})
    comp_upload=st.file_uploader('Upload comparable-sales CSV',type='csv')
    st.download_button('Download comparable-sales template',comps.to_csv(index=False).encode(),'hotel_comparable_sales_template.csv','text/csv')
    if comp_upload:
        try:
            candidate=pd.read_csv(comp_upload)
            if not set(comps.columns).issubset(candidate.columns):raise ValueError('Expected columns: '+', '.join(comps.columns))
            comps=candidate[list(comps.columns)]
        except Exception as e:st.error(f'Comparable CSV error: {e}')
    edited=st.data_editor(comps,num_rows='dynamic',hide_index=True,width='stretch')
    for col in ['Sale price (AUD)','Keys','Adjustment (%)']:edited[col]=pd.to_numeric(edited[col],errors='coerce')
    valid=edited.dropna(subset=['Sale price (AUD)','Keys','Adjustment (%)']).copy()
    valid=valid[(valid['Sale price (AUD)']>0)&(valid.Keys>0)&valid['Adjustment (%)'].between(-90,200)]
    comparable_value=None
    if not valid.empty:
        valid['Adjusted price per key']=valid['Sale price (AUD)']/valid.Keys*(1+valid['Adjustment (%)']/100)
        valid['Subject value']=valid['Adjusted price per key']*rooms
        comparable_value=float(valid['Subject value'].median())
        st.metric('Comparable sales indication',f'A${comparable_value/1e6:,.2f}M')
        st.dataframe(valid,hide_index=True,width='stretch')
    st.subheader('Valuation reconciliation')
    a,b,c=st.columns(3)
    wc=a.number_input('Capitalization weight %',0,100,35)
    wd=b.number_input('DCF weight %',0,100,45)
    ws=c.number_input('Sales weight %',0,100,20)
    methods={'Capitalization':capitalized,'DCF':dcf_value}
    weights={'Capitalization':wc,'DCF':wd,'Comparable sales':ws}
    if comparable_value is not None:methods['Comparable sales']=comparable_value
    total=sum(weights[k] for k in methods)
    if total:
        reconciled=sum(v*weights[k] for k,v in methods.items())/total
        st.metric('Reconciled indicative value',f'A${reconciled/1e6:,.2f}M')
        st.metric('Value per key',f'A${reconciled/rooms:,.0f}')
        report=io.BytesIO()
        with pd.ExcelWriter(report,engine='openpyxl') as writer:
            history.to_excel(writer,'Historical P&L',index=False)
            forecast11.to_excel(writer,'Operating forecast',index=False)
            valid.to_excel(writer,'Comparable sales',index=False)
            pd.DataFrame([{'Method':k,'Value':v,'Weight':weights[k]/total} for k,v in methods.items()]).to_excel(writer,'Valuation reconciliation',index=False)
        st.download_button('Download valuation Excel workbook',report.getvalue(),'MAIECC_Hotel_Valuation.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    else:st.warning('Select at least one positive method weight.')

st.warning('Simplified unlevered valuation, not an appraisal. Historical CSV is annual and uses positive expense values. The forecast uses the latest historical year as an operating ratio baseline, then applies adjustable growth and inflation assumptions. No taxes, debt, working-capital changes or major renovation programs are modelled. Payroll growth is independent of occupancy; review staffing assumptions, seasonality, management contracts and FF&E reserve conventions before relying on results.')
st.caption('MAIECC Global | Predict. Optimize. Decide.')

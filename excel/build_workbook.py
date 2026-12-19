import pandas as pd, numpy as np
from pathlib import Path
from scipy import stats
from scipy.optimize import linprog
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList

ROOT = Path(__file__).resolve().parents[1]
raw = pd.read_excel(ROOT/'data/raw/student_survey_response_data.xlsx')
cl  = pd.read_csv(ROOT/'data/cleaned/cleaned_survey.csv', parse_dates=['timestamp'])
audit = pd.read_csv(ROOT/'data/cleaned/cleaning_audit_log.csv')
metrics = pd.read_csv(ROOT/'data/cleaned/quality_metrics_before_after.csv', index_col=0)
N = len(cl); R1, RN = 2, N+1

F = 'Arial'
f_norm = Font(name=F, size=10); f_bold = Font(name=F, size=10, bold=True); f_title = Font(name=F, size=14, bold=True, color='1F3864')
f_hdr = Font(name=F, size=10, bold=True, color='FFFFFF'); f_in = Font(name=F, size=10, color='0000FF'); f_link = Font(name=F, size=10, color='008000')
f_note = Font(name=F, size=9, italic=True, color='595959')
fill_hdr = PatternFill('solid', fgColor='1F3864'); fill_sub = PatternFill('solid', fgColor='D9E2F3'); fill_key = PatternFill('solid', fgColor='FFFF00')
fill_ok = PatternFill('solid', fgColor='E2EFDA'); fill_bad = PatternFill('solid', fgColor='FCE4D6')
thin = Side(style='thin', color='BFBFBF'); box = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()
def sheet(name, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = name; ws.sheet_view.showGridLines = False; return ws
def put(ws, ref, v, font=f_norm, fmt=None, fill=None, al=None, border=False):
    c = ws[ref]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if al: c.alignment = al
    if border: c.border = box
    return c
def header_row(ws, row, labels, col0=1):
    for i, t in enumerate(labels):
        put(ws, f'{L(col0+i)}{row}', t, f_hdr, fill=fill_hdr, al=Alignment(horizontal='center', vertical='center', wrap_text=True), border=True)
def title(ws, t, sub=None):
    put(ws, 'A1', t, f_title)
    if sub: put(ws, 'A2', sub, f_note)
wrap = Alignment(wrap_text=True, vertical='top')

# ================= 1_Raw_Data =================
ws1 = sheet('1_Raw_Data', first=True)
header_row(ws1, 1, list(raw.columns))
for r, row in enumerate(raw.itertuples(index=False), 2):
    for c, v in enumerate(row, 1):
        if pd.isna(v): continue
        cell = ws1.cell(r, c, v.to_pydatetime() if isinstance(v, pd.Timestamp) else (v.item() if hasattr(v,'item') else v)); cell.font = f_norm
        if c == 1: cell.number_format = 'yyyy-mm-dd hh:mm:ss'
ws1.freeze_panes = 'B2'
for c in range(1, raw.shape[1]+1): ws1.column_dimensions[L(c)].width = 16
ws1.column_dimensions['A'].width = 21; ws1.column_dimensions['N'].width = 30
rawcol = {n: L(i+1) for i, n in enumerate(raw.columns)}           # raw column letters

# ================= 2_Cleaned_Data =================
ws2 = sheet('2_Cleaned_Data')
cols = list(cl.columns)
cc = {n: L(i+1) for i, n in enumerate(cols)}                       # cleaned column letters
def rng(name, sheet_='2_Cleaned_Data'): return f"'{sheet_}'!${cc[name]}${R1}:${cc[name]}${RN}"
FORMULA_COLS = {
 'early_batch_flag': lambda r: f'=IF({cc["timestamp"]}{r}="",0,1)',
 'response_date':    lambda r: f'=IF({cc["timestamp"]}{r}="","",INT({cc["timestamp"]}{r}))',
 'response_hour':    lambda r: f'=IF({cc["timestamp"]}{r}="","",HOUR({cc["timestamp"]}{r}))',
 'stress_index':     lambda r: f'=ROUND(AVERAGE({cc["money_stress"]}{r},{cc["workload_stress"]}{r},{cc["family_duties"]}{r}),2)',
 'support_index':    lambda r: f'=ROUND(AVERAGE({cc["family_support"]}{r},{cc["teacher_support"]}{r}),2)',
 'risk_label':       lambda r: f'=IF({cc["dropout_risk"]}{r}=1,"At Risk","Not At Risk")',
 'study_year_order': lambda r: f'=IF({cc["study_year"]}{r}="Short course",0,IF({cc["study_year"]}{r}="Year 1",1,IF({cc["study_year"]}{r}="Year 2",2,IF({cc["study_year"]}{r}="Year 3",3,IF({cc["study_year"]}{r}="Year 4 or above",4,-1)))))',
 'reason_count':     lambda r: f'=SUM({cc["reason_money"]}{r}:{cc["reason_other"]}{r})',
}
# extra Excel-only (Option A) columns demonstrating the same cleaning with formulas
extra = ['raw_blank_cells_xl','gender_xl','funding_source_xl','money_stress_xl','commute_min_code_xl','xl_vs_python_check']
allcols = cols + extra
ec = {n: L(len(cols)+i+1) for i, n in enumerate(extra)}
header_row(ws2, 1, allcols)
for n in FORMULA_COLS: ws2[f'{cc[n]}1'].fill = PatternFill('solid', fgColor='548235')
for n in extra:       ws2[f'{ec[n]}1'].fill = PatternFill('solid', fgColor='BF8F00')
rawrng = lambda n: f"'1_Raw_Data'!${rawcol[n]}${R1}:${rawcol[n]}${RN}"
for i in range(N):
    r = i + 2
    for n in cols:
        c = ws2[f'{cc[n]}{r}']
        if n in FORMULA_COLS: c.value = FORMULA_COLS[n](r)
        else:
            v = cl.at[i, n]
            if pd.isna(v): continue
            c.value = v.to_pydatetime() if isinstance(v, pd.Timestamp) else (v.item() if hasattr(v, 'item') else v)
        c.font = f_norm
    ws2[f'{cc["timestamp"]}{r}'].number_format = 'yyyy-mm-dd hh:mm:ss'
    ws2[f'{cc["response_date"]}{r}'].number_format = 'yyyy-mm-dd'
    ws2[f'{ec["raw_blank_cells_xl"]}{r}'] = f"=COUNTBLANK('1_Raw_Data'!A{r}:{L(raw.shape[1])}{r})"
    ws2[f'{ec["gender_xl"]}{r}'] = f"=IF(TRIM('1_Raw_Data'!{rawcol['gender']}{r})=\"\",\"Unknown\",TRIM(CLEAN('1_Raw_Data'!{rawcol['gender']}{r})))"
    ws2[f'{ec["funding_source_xl"]}{r}'] = f"=IF(TRIM('1_Raw_Data'!{rawcol['funding_source']}{r})=\"\",\"Unknown\",TRIM(CLEAN('1_Raw_Data'!{rawcol['funding_source']}{r})))"
    ws2[f'{ec["money_stress_xl"]}{r}'] = f"=IF('1_Raw_Data'!{rawcol['money_stress']}{r}=\"\",MEDIAN({rawrng('money_stress')}),'1_Raw_Data'!{rawcol['money_stress']}{r})"
    ws2[f'{ec["commute_min_code_xl"]}{r}'] = f"=IF('1_Raw_Data'!{rawcol['commute_min_code']}{r}=\"\",MODE({rawrng('commute_min_code')}),'1_Raw_Data'!{rawcol['commute_min_code']}{r})"
    ws2[f'{ec["xl_vs_python_check"]}{r}'] = (f'=IF(AND({ec["gender_xl"]}{r}={cc["gender"]}{r},{ec["funding_source_xl"]}{r}={cc["funding_source"]}{r},'
                                            f'{ec["money_stress_xl"]}{r}={cc["money_stress"]}{r},{ec["commute_min_code_xl"]}{r}={cc["commute_min_code"]}{r}),"OK","CHECK")')
    for n in extra: ws2[f'{ec[n]}{r}'].font = f_norm
ws2.freeze_panes = 'C2'
for c in range(1, len(allcols)+1): ws2.column_dimensions[L(c)].width = 15
ws2.column_dimensions[cc['timestamp']].width = 20; ws2.column_dimensions[cc['dropout_reason']].width = 32
ws2.row_dimensions[1].height = 42
put(ws2, f'{L(len(allcols)+2)}1', 'Legend: dark-blue header = cleaned value (Python Option B) | green header = formula-driven transformation column | gold header = Excel (Option A) re-implementation used to cross-check Python. xl_vs_python_check should read OK in every row.', f_note)

# ---------------- helper: column ranges on cleaned sheet ----------------
RISK = rng('dropout_risk'); 
# ================= 3_Hypothesis Testing =================
ws3 = sheet('3_Hypothesis Testing')
title(ws3, 'Hypothesis Testing – drivers of dropout risk (α = 0.05)', 'All statistics below are LIVE formulas on 2_Cleaned_Data and mirror the Excel Data Analysis ToolPak output layout. "Python check" cells are hard-coded scipy results for audit.')
put(ws3, 'A3', 'Significance level α', f_bold); put(ws3, 'B3', 0.05, f_in, '0.00', fill_key)
for col, w in zip('ABCDEFGH', [44, 18, 18, 18, 18, 18, 18, 40]): ws3.column_dimensions[col].width = w
ALPHA = '$B$3'
def ttest_block(ws, r0, label, var, h0, h1, py):
    x = rng(var)
    put(ws, f'A{r0}', label, Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
    for c in 'BCDEFGH': ws[f'{c}{r0}'].fill = fill_sub
    put(ws, f'A{r0+1}', 'H0', f_bold); put(ws, f'B{r0+1}', h0, al=Alignment(wrap_text=False))
    put(ws, f'A{r0+2}', 'H1', f_bold); put(ws, f'B{r0+2}', h1)
    put(ws, f'A{r0+3}', 't-Test: Two-Sample Assuming Unequal Variances', f_bold)
    header_row(ws, r0+4, ['', 'At Risk', 'Not At Risk'])
    for j, (lab, g) in enumerate([('At Risk', 1), ('Not At Risk', 0)]):
        col = 'B' if g == 1 else 'C'
        ws[f'{col}{r0+6}'] = f'=COUNTIFS({RISK},{g})'
        ws[f'{col}{r0+5}'] = f'=AVERAGEIFS({x},{RISK},{g})'
        ws[f'{col}{r0+7}'] = f'=SUMPRODUCT(({RISK}={g})*({x}-{col}{r0+5})^2)/({col}{r0+6}-1)'
    labels = ['Mean','Observations','Variance','Hypothesized Mean Difference','df (Welch, rounded)','t Stat','P(T<=t) one-tail','t Critical one-tail','P(T<=t) two-tail','t Critical two-tail']
    for k, lab in enumerate(labels): put(ws, f'A{r0+5+k}', lab, f_norm, border=True)
    ws[f'B{r0+8}'] = 0
    ws[f'B{r0+9}'] = f'=ROUND((B{r0+7}/B{r0+6}+C{r0+7}/C{r0+6})^2/((B{r0+7}/B{r0+6})^2/(B{r0+6}-1)+(C{r0+7}/C{r0+6})^2/(C{r0+6}-1)),0)'
    ws[f'B{r0+10}'] = f'=(B{r0+5}-C{r0+5}-B{r0+8})/SQRT(B{r0+7}/B{r0+6}+C{r0+7}/C{r0+6})'
    ws[f'B{r0+11}'] = f'=TDIST(ABS(B{r0+10}),B{r0+9},1)'
    ws[f'B{r0+12}'] = f'=TINV(2*{ALPHA},B{r0+9})'
    ws[f'B{r0+13}'] = f'=TDIST(ABS(B{r0+10}),B{r0+9},2)'
    ws[f'B{r0+14}'] = f'=TINV({ALPHA},B{r0+9})'
    for rr in range(r0+5, r0+15):
        for col in 'BC':
            ws[f'{col}{rr}'].font = f_norm; ws[f'{col}{rr}'].number_format = '0.0000' if rr not in (r0+6, r0+9) else '0'; ws[f'{col}{rr}'].border = box
    put(ws, f'A{r0+15}', 'Decision (p two-tail < α ?)', f_bold)
    ws[f'B{r0+15}'] = f'=IF(B{r0+13}<{ALPHA},"Reject H0","Fail to reject H0")'; ws[f'B{r0+15}'].font = f_bold; ws[f'B{r0+15}'].fill = fill_ok
    put(ws, f'D{r0+5}', 'Python check (scipy Welch)', f_bold); put(ws, f'D{r0+6}', 't Stat'); put(ws, f'E{r0+6}', py[0], f_in, '0.0000'); put(ws, f'D{r0+7}', 'p two-tail'); put(ws, f'E{r0+7}', py[1], f_in, '0.00E+00')
    return r0 + 17
a, b = cl[cl.dropout_risk==1], cl[cl.dropout_risk==0]
t1 = stats.ttest_ind(a.money_stress, b.money_stress, equal_var=False); t2 = stats.ttest_ind(a.completion_confidence, b.completion_confidence, equal_var=False)
r = 5
r = ttest_block(ws3, r, 'TEST 1 · Two-sample t-test – financial stress (money_stress, 1-5)', 'money_stress',
                'μ(at-risk) = μ(not at-risk): money stress is the same for both groups', 'μ(at-risk) ≠ μ(not at-risk)', (t1.statistic, t1.pvalue))
put(ws3, f'A{r-1}', 'Business decision: Reject H0 – at-risk students report markedly higher money stress (mean ≈3.3 vs 2.4). Financial-pressure support (aid, work-study, fee plans) should be targeted at them.', f_bold)
r += 2
r = ttest_block(ws3, r, 'TEST 2 · Two-sample t-test – confidence of completing the degree (completion_confidence, 1-5)', 'completion_confidence',
                'μ(at-risk) = μ(not at-risk) for completion confidence', 'μ(at-risk) ≠ μ(not at-risk)', (t2.statistic, t2.pvalue))
put(ws3, f'A{r-1}', 'Business decision: Reject H0 – confidence is far lower among at-risk students (≈3.1 vs 4.5): a cheap, early warning question for advisers.', f_bold)
r += 2
# ---- ANOVA
g_levels = ['Family', 'My own work', 'Scholarship', 'Loan or other']
x = rng('money_stress'); fs = rng('funding_source')
put(ws3, f'A{r}', 'TEST 3 · Single-factor ANOVA – money_stress by funding_source', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
for c in 'BCDEFGH': ws3[f'{c}{r}'].fill = fill_sub
put(ws3, f'A{r+1}', 'H0', f_bold); put(ws3, f'B{r+1}', 'All four funding groups have the same mean money stress')
put(ws3, f'A{r+2}', 'H1', f_bold); put(ws3, f'B{r+2}', 'At least one funding group has a different mean (5 "Unknown" rows excluded)')
header_row(ws3, r+3, ['SUMMARY – Groups', 'Count', 'Sum', 'Average', 'Variance'])
a0 = r + 4
for i, gname in enumerate(g_levels):
    rr = a0 + i
    put(ws3, f'A{rr}', gname, border=True)
    ws3[f'B{rr}'] = f'=COUNTIFS({fs},A{rr})'; ws3[f'C{rr}'] = f'=SUMIFS({x},{fs},A{rr})'; ws3[f'D{rr}'] = f'=C{rr}/B{rr}'
    ws3[f'E{rr}'] = f'=SUMPRODUCT(({fs}=A{rr})*({x}-D{rr})^2)/(B{rr}-1)'
    for col, fm in zip('BCDE', ['0', '0', '0.0000', '0.0000']): ws3[f'{col}{rr}'].number_format = fm; ws3[f'{col}{rr}'].font = f_norm; ws3[f'{col}{rr}'].border = box
a1 = a0 + 3; gm = a1 + 1
put(ws3, f'A{gm}', 'Grand mean', f_bold); ws3[f'B{gm}'] = f'=SUM(C{a0}:C{a1})/SUM(B{a0}:B{a1})'; ws3[f'B{gm}'].number_format = '0.0000'
header_row(ws3, gm+2, ['ANOVA – Source of Variation', 'SS', 'df', 'MS', 'F', 'P-value', 'F crit'])
b0 = gm + 3
put(ws3, f'A{b0}', 'Between Groups', border=True); put(ws3, f'A{b0+1}', 'Within Groups', border=True); put(ws3, f'A{b0+2}', 'Total', border=True)
ws3[f'B{b0}'] = f'=SUMPRODUCT(B{a0}:B{a1},(D{a0}:D{a1}-$B${gm})^2)'
ws3[f'B{b0+1}'] = f'=SUMPRODUCT(B{a0}:B{a1}-1,E{a0}:E{a1})'
ws3[f'B{b0+2}'] = f'=B{b0}+B{b0+1}'
ws3[f'C{b0}'] = f'=COUNTA(A{a0}:A{a1})-1'; ws3[f'C{b0+1}'] = f'=SUM(B{a0}:B{a1})-COUNTA(A{a0}:A{a1})'; ws3[f'C{b0+2}'] = f'=C{b0}+C{b0+1}'
ws3[f'D{b0}'] = f'=B{b0}/C{b0}'; ws3[f'D{b0+1}'] = f'=B{b0+1}/C{b0+1}'
ws3[f'E{b0}'] = f'=D{b0}/D{b0+1}'; ws3[f'F{b0}'] = f'=FDIST(E{b0},C{b0},C{b0+1})'; ws3[f'G{b0}'] = f'=FINV({ALPHA},C{b0},C{b0+1})'
for rr in range(b0, b0+3):
    for col in 'BCDEFG': ws3[f'{col}{rr}'].font = f_norm; ws3[f'{col}{rr}'].border = box; ws3[f'{col}{rr}'].number_format = '0.0000' if col != 'C' else '0'
put(ws3, f'A{b0+3}', 'Decision (P-value < α ?)', f_bold); ws3[f'B{b0+3}'] = f'=IF(F{b0}<{ALPHA},"Reject H0","Fail to reject H0")'; ws3[f'B{b0+3}'].font = f_bold; ws3[f'B{b0+3}'].fill = fill_ok
gg = cl[cl.funding_source != 'Unknown']; fa = stats.f_oneway(*[q.money_stress.values for _, q in gg.groupby('funding_source')])
put(ws3, f'D{b0+3}', 'Python check F / p:', f_bold); put(ws3, f'E{b0+3}', fa.statistic, f_in, '0.0000'); put(ws3, f'F{b0+3}', fa.pvalue, f_in, '0.00E+00')
put(ws3, f'A{b0+4}', 'Business decision: Reject H0 – students who fund their studies by their OWN WORK have the highest money stress (≈3.3) and those on Loan/other the lowest (≈2.3). Prioritise work-study/fee-instalment support for self-funded students.', f_bold)
r = b0 + 6
# ---- chi-square
def chi_block(ws, r0, label, var, levels, h0, h1, base_label):
    v = rng(var)
    put(ws, f'A{r0}', label, Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
    for c in 'BCDEFGH': ws[f'{c}{r0}'].fill = fill_sub
    put(ws, f'A{r0+1}', 'H0', f_bold); put(ws, f'B{r0+1}', h0); put(ws, f'A{r0+2}', 'H1', f_bold); put(ws, f'B{r0+2}', h1)
    k = len(levels)
    header_row(ws, r0+3, ['OBSERVED – ' + base_label, 'Not At Risk (0)', 'At Risk (1)', 'Row total'])
    o0 = r0 + 4
    for i, lv in enumerate(levels):
        rr = o0 + i; put(ws, f'A{rr}', lv, border=True)
        ws[f'B{rr}'] = f'=COUNTIFS({v},$A{rr},{RISK},0)'; ws[f'C{rr}'] = f'=COUNTIFS({v},$A{rr},{RISK},1)'; ws[f'D{rr}'] = f'=B{rr}+C{rr}'
    ot = o0 + k; put(ws, f'A{ot}', 'Column total', f_bold, border=True)
    for col in 'BCD': ws[f'{col}{ot}'] = f'=SUM({col}{o0}:{col}{ot-1})'
    header_row(ws, ot+2, ['EXPECTED (row×col / total)', 'Not At Risk (0)', 'At Risk (1)'])
    e0 = ot + 3
    for i, lv in enumerate(levels):
        rr = e0 + i; put(ws, f'A{rr}', lv, border=True)
        ws[f'B{rr}'] = f'=$D{o0+i}*B${ot}/$D${ot}'; ws[f'C{rr}'] = f'=$D{o0+i}*C${ot}/$D${ot}'
    et = e0 + k
    header_row(ws, et+1, ['CONTRIBUTION (O-E)²/E', 'Not At Risk (0)', 'At Risk (1)'])
    c0 = et + 2
    for i, lv in enumerate(levels):
        rr = c0 + i; put(ws, f'A{rr}', lv, border=True)
        ws[f'B{rr}'] = f'=(B{o0+i}-B{e0+i})^2/B{e0+i}'; ws[f'C{rr}'] = f'=(C{o0+i}-C{e0+i})^2/C{e0+i}'
    ct_ = c0 + k
    for rr in list(range(o0, ot+1)) + list(range(e0, e0+k)) + list(range(c0, c0+k)):
        for col in 'BCD':
            cell = ws[f'{col}{rr}']; cell.font = f_norm; cell.border = box; cell.number_format = '0' if rr <= ot else '0.00'
    put(ws, f'A{ct_}', 'Chi-square statistic', f_bold, border=True);  ws[f'B{ct_}'] = f'=SUM(B{c0}:C{ct_-1})'
    put(ws, f'A{ct_+1}', 'df = (rows-1)(cols-1)', f_bold, border=True); ws[f'B{ct_+1}'] = f'={k-1}'
    put(ws, f'A{ct_+2}', 'Critical value (α)', f_bold, border=True); ws[f'B{ct_+2}'] = f'=CHIINV({ALPHA},B{ct_+1})'
    put(ws, f'A{ct_+3}', 'P-value', f_bold, border=True); ws[f'B{ct_+3}'] = f'=CHIDIST(B{ct_},B{ct_+1})'
    put(ws, f'A{ct_+4}', 'P-value check CHITEST(obs,exp)', f_bold, border=True); ws[f'B{ct_+4}'] = f'=CHITEST(B{o0}:C{ot-1},B{e0}:C{et-1})'
    for q in range(ct_, ct_+5): ws[f'B{q}'].number_format = '0.0000' if q != ct_+1 else '0'; ws[f'B{q}'].font = f_bold; ws[f'B{q}'].border = box
    put(ws, f'A{ct_+5}', 'Decision', f_bold); ws[f'B{ct_+5}'] = f'=IF(B{ct_+3}<{ALPHA},"Reject H0","Fail to reject H0")'; ws[f'B{ct_+5}'].font = f_bold; ws[f'B{ct_+5}'].fill = fill_ok
    return ct_, ct_ + 7
ct_, r = chi_block(ws3, r, 'TEST 4 · Chi-square test of independence – funding_source × dropout_risk', 'funding_source', g_levels,
                   'Dropout risk is independent of funding source', 'Dropout risk is associated with funding source ("Unknown" excluded)', 'funding source')
ch = stats.chi2_contingency(pd.crosstab(gg.funding_source, gg.dropout_risk)); put(ws3, f'D{ct_}', 'Python check χ² / p:', f_bold); put(ws3, f'E{ct_}', ch[0], f_in, '0.0000'); put(ws3, f'F{ct_}', ch[1], f_in, '0.0000')
put(ws3, f'A{r-1}', 'Business decision: Reject H0 – risk differs by funding source (own-work ≈56% at risk vs loan/other ≈29%). Self-funded students are the priority segment.', f_bold); r += 2
hh = cl[cl.origin != 'Unknown']
ct2, r = chi_block(ws3, r, 'TEST 5 · Chi-square test of independence – origin × dropout_risk', 'origin', ['Phnom Penh', 'Another city', 'Rural area'],
                   'Dropout risk is independent of where the student comes from', 'Dropout risk is associated with origin ("Unknown" excluded)', 'origin')
ch2 = stats.chi2_contingency(pd.crosstab(hh.origin, hh.dropout_risk)); put(ws3, f'D{ct2}', 'Python check χ² / p:', f_bold); put(ws3, f'E{ct2}', ch2[0], f_in, '0.0000'); put(ws3, f'F{ct2}', ch2[1], f_in, '0.0000')
put(ws3, f'A{r-1}', 'Business decision: Fail to reject H0 – no evidence that rural vs city origin changes risk; do not target interventions on geography alone.', f_bold)
HYP_ROWS = dict(t1=5, ct_=ct_)

# ================= 5_Regression_Report =================
ws5 = sheet('5_Regression_Report')   # created now, reordered later
title(ws5, 'Multiple Linear Regression – predicting dropout_thoughts_code (1-4)', 'LINEST-based Summary Output (Excel ToolPak layout). Inputs are linked to 2_Cleaned_Data in columns N:W below. Outcome is an ordinal 1-4 score treated as continuous; the logistic model for the 0/1 target is in notebook 03.')
preds = ['money_stress','workload_stress','family_support','teacher_support','completion_confidence','attendance_code','failed_courses_code','work_hours_code']
K = len(preds); DC0 = 14   # data starts column N
header_row(ws5, 4, ['y: dropout_thoughts_code'] + preds, col0=DC0)
for i in range(N):
    rr = 5 + i
    ws5[f'{L(DC0)}{rr}'] = f"='2_Cleaned_Data'!{cc['dropout_thoughts_code']}{i+2}"; ws5[f'{L(DC0)}{rr}'].font = f_link
    for j, p in enumerate(preds):
        ws5[f'{L(DC0+1+j)}{rr}'] = f"='2_Cleaned_Data'!{cc[p]}{i+2}"; ws5[f'{L(DC0+1+j)}{rr}'].font = f_link
yR = f'${L(DC0)}$5:${L(DC0)}${4+N}'; xR = f'${L(DC0+1)}$5:${L(DC0+K)}${4+N}'
LR = 30   # raw LINEST block top row
put(ws5, f'A{LR-1}', 'Raw LINEST output (array formula; coefficients appear in REVERSE order of predictors, intercept last)', f_bold)
ws5[f'A{LR}'] = ArrayFormula(f'A{LR}:{L(K+1)}{LR+4}', f"=IFERROR(LINEST({yR},{xR},TRUE,TRUE),\"\")")
for rr in range(LR, LR+5):
    for cidx in range(1, K+2): ws5[f'{L(cidx)}{rr}'].number_format = '0.0000'; ws5[f'{L(cidx)}{rr}'].font = f_norm
put(ws5, 'A4', 'Regression Statistics', f_bold)
stat_rows = [('Multiple R', f'=SQRT(A{LR+2})'), ('R Square', f'=A{LR+2}'), ('Adjusted R Square', f'=1-(1-B6)*(B10-1)/(B10-{K}-1)'),
             ('Standard Error', f'=B{LR+2}'), ('Observations', f'=COUNT({yR})')]
for i, (lab, fm) in enumerate(stat_rows):
    put(ws5, f'A{5+i}', lab, f_norm, border=True); ws5[f'B{5+i}'] = fm; ws5[f'B{5+i}'].font = f_norm; ws5[f'B{5+i}'].number_format = '0.0000' if lab != 'Observations' else '0'; ws5[f'B{5+i}'].border = box
ws5['B6'] = f'=A{LR+2}'; ws5['B7'] = f'=1-(1-B6)*(B9-1)/(B9-{K}-1)'; ws5['B8'] = f'=B{LR+2}'; ws5['B9'] = f'=COUNT({yR})'
ws5['B5'] = '=SQRT(B6)'; ws5['B7'].number_format = '0.0000'
# fix mapping (Multiple R row5, R2 row6, adj row7, SE row8, N row9)
ws5['B8'] = f'=B{LR+2}'   # placeholder replaced below
ws5['B6'] = f'=A{LR+2}'
ws5['B8'] = f'=B{LR+2}'
put(ws5, 'A11', 'ANOVA', f_bold)
header_row(ws5, 12, ['', 'df', 'SS', 'MS', 'F', 'Significance F'])
ws5['A13'] = 'Regression'; ws5['A14'] = 'Residual'; ws5['A15'] = 'Total'
ws5['B13'] = K; ws5['B14'] = f'=B{LR+3}'; ws5['B15'] = '=B13+B14'
ws5['C13'] = f'=A{LR+4}'; ws5['C14'] = f'=B{LR+4}'; ws5['C15'] = '=C13+C14'
ws5['D13'] = '=C13/B13'; ws5['D14'] = '=C14/B14'; ws5['E13'] = '=D13/D14'; ws5['F13'] = '=FDIST(E13,B13,B14)'
for rr in range(13, 16):
    for col in 'ABCDEF': ws5[f'{col}{rr}'].font = f_norm; ws5[f'{col}{rr}'].border = box; ws5[f'{col}{rr}'].number_format = '0.0000' if col not in 'AB' else 'General'
ws5['F13'].number_format = '0.00E+00'
header_row(ws5, 17, ['', 'Coefficients', 'Standard Error', 't Stat', 'P-value', 'Lower 95%', 'Upper 95%', 'Significant at 5%?'])
names = ['Intercept'] + preds
for i, nme in enumerate(names):
    rr = 18 + i; put(ws5, f'A{rr}', nme, f_norm, border=True)
    col = L(K+1) if i == 0 else L(K+1-i)          # intercept is last LINEST col; predictor i -> col (K+1-i)
    ws5[f'B{rr}'] = f'={col}{LR}'; ws5[f'C{rr}'] = f'={col}{LR+1}'; ws5[f'D{rr}'] = f'=B{rr}/C{rr}'
    ws5[f'E{rr}'] = f'=TDIST(ABS(D{rr}),$B$14,2)'; ws5[f'F{rr}'] = f'=B{rr}-TINV(0.05,$B$14)*C{rr}'; ws5[f'G{rr}'] = f'=B{rr}+TINV(0.05,$B$14)*C{rr}'
    ws5[f'H{rr}'] = f'=IF(E{rr}<0.05,"Yes","No")'
    for c_ in 'BCDEFGH': ws5[f'{c_}{rr}'].font = f_norm; ws5[f'{c_}{rr}'].border = box; ws5[f'{c_}{rr}'].number_format = '0.0000'
ws5['A27'] = 'Model equation'; ws5['A27'].font = f_bold
eq = '="Predicted score = "&TEXT(B18,"0.000")' + ''.join(f'&" "&TEXT(B{19+j},"+0.000;-0.000")&"×{p}"' for j, p in enumerate(preds))
ws5['B27'] = eq; ws5['B27'].font = f_norm
ws5['A28'] = 'Interpretation'; ws5['A28'].font = f_bold
put(ws5, 'B28', 'R² ≈ 0.70: the 8 predictors explain about 70% of the variation in dropout-thought severity; F-test is highly significant. Higher money stress, workload stress and failed courses RAISE the score; higher completion confidence, attendance and family support LOWER it. Teacher support and work hours are not significant at 5% once the others are controlled. Association, not proof of causation.', f_norm)
ws5.column_dimensions['A'].width = 30
for c_ in 'BCDEFGH': ws5.column_dimensions[c_].width = 16
for j in range(K+1): ws5.column_dimensions[L(DC0+j)].width = 14
# NB: LINEST raw block occupies A30:I34 ; model eq B27 can overflow to the right
REG_COEF = {p: f"'5_Regression_Report'!$B${19+j}" for j, p in enumerate(preds)}; REG_INT = "'5_Regression_Report'!$B$18"

# ================= 4_Dashboard =================
ws4 = sheet('4_Dashboard')
title(ws4, 'Dashboard – Student Dropout Risk (formula-driven)', 'Optional tab. All numbers are live formulas on 2_Cleaned_Data. To add Pivot Tables/Slicers: select 2_Cleaned_Data → Insert → PivotTable → add slicers for funding_source, origin, study_year.')
kp = [('Responses', f'=COUNT({rng("response_id")})', '0'), ('At-risk respondents', f'=SUM({RISK})', '0'), ('At-risk rate', f'=B5/B4', '0.0%'),
      ('Avg money stress (at risk)', f'=AVERAGEIFS({rng("money_stress")},{RISK},1)', '0.00'), ('Avg money stress (not at risk)', f'=AVERAGEIFS({rng("money_stress")},{RISK},0)', '0.00'),
      ('Avg completion confidence (at risk)', f'=AVERAGEIFS({rng("completion_confidence")},{RISK},1)', '0.00'), ('Avg completion confidence (not at risk)', f'=AVERAGEIFS({rng("completion_confidence")},{RISK},0)', '0.00')]
for i, (lab, fm, nf) in enumerate(kp):
    put(ws4, f'A{4+i}', lab, f_bold, border=True, fill=fill_sub); put(ws4, f'B{4+i}', fm, f_norm, nf, border=True)
ws4.column_dimensions['A'].width = 38
for c_ in 'BCDEFG': ws4.column_dimensions[c_].width = 16
header_row(ws4, 13, ['Funding source', 'Responses', 'At risk', 'Risk %'])
for i, lv in enumerate(g_levels):
    rr = 14 + i; put(ws4, f'A{rr}', lv, border=True)
    ws4[f'B{rr}'] = f'=COUNTIFS({rng("funding_source")},A{rr})'; ws4[f'C{rr}'] = f'=COUNTIFS({rng("funding_source")},A{rr},{RISK},1)'; ws4[f'D{rr}'] = f'=C{rr}/B{rr}'
    ws4[f'D{rr}'].number_format = '0.0%'
header_row(ws4, 20, ['Study year', 'Responses', 'At risk', 'Risk %'])
for i, lv in enumerate(['Year 1','Year 2','Year 3','Year 4 or above','Short course']):
    rr = 21 + i; put(ws4, f'A{rr}', lv, border=True)
    ws4[f'B{rr}'] = f'=COUNTIFS({rng("study_year")},A{rr})'; ws4[f'C{rr}'] = f'=COUNTIFS({rng("study_year")},A{rr},{RISK},1)'; ws4[f'D{rr}'] = f'=C{rr}/B{rr}'; ws4[f'D{rr}'].number_format = '0.0%'
header_row(ws4, 28, ['Reason cited (answered only)', 'Students', '% of answered'])
rs = [('Money','reason_money'),('Courses too difficult','reason_courses_too_difficult'),('Low motivation','reason_low_motivation'),('Work','reason_work'),('Family','reason_family'),('Other','reason_other'),('Health','reason_health')]
for i, (lab, col) in enumerate(rs):
    rr = 29 + i; put(ws4, f'A{rr}', lab, border=True)
    ws4[f'B{rr}'] = f'=SUMIFS({rng(col)},{rng("reason_not_answered")},0,{rng("dropout_reason")},"<>Not applicable")'
    ws4[f'C{rr}'] = f'=B{rr}/COUNTIFS({rng("reason_not_answered")},0,{rng("dropout_reason")},"<>Not applicable")'; ws4[f'C{rr}'].number_format = '0.0%'
header_row(ws4, 38, ['Mean score (1-5)', 'At risk', 'Not at risk'])
for i, v in enumerate(['money_stress','workload_stress','family_support','teacher_support','completion_confidence']):
    rr = 39 + i; put(ws4, f'A{rr}', v, border=True)
    ws4[f'B{rr}'] = f'=AVERAGEIFS({rng(v)},{RISK},1)'; ws4[f'C{rr}'] = f'=AVERAGEIFS({rng(v)},{RISK},0)'
    for c_ in 'BC': ws4[f'{c_}{rr}'].number_format = '0.00'
for rr in range(14, 44):
    for c_ in 'ABCD':
        if ws4[f'{c_}{rr}'].value is not None: ws4[f'{c_}{rr}'].font = f_norm; ws4[f'{c_}{rr}'].border = box
def bar(title_, cats, vals, anchor, ytitle, pct=False, titles_from_data=True):
    ch = BarChart(); ch.type = 'col'; ch.title = title_; ch.style = 10; ch.height = 7.5; ch.width = 14
    ch.add_data(vals, titles_from_data=titles_from_data); ch.set_categories(cats); ch.roundedCorners = False
    ch.y_axis.title = ytitle; ch.x_axis.delete = False; ch.y_axis.delete = False
    ch.legend.overlay = False if ch.legend else None
    if pct: ch.y_axis.number_format = '0%'
    ws4.add_chart(ch, anchor); return ch
c1 = bar('At-risk rate by funding source', Reference(ws4, min_col=1, min_row=14, max_row=17), Reference(ws4, min_col=4, min_row=13, max_row=17), 'F3', 'At-risk %', True); c1.legend = None
c2 = bar('Mean score by risk group (1-5)', Reference(ws4, min_col=1, min_row=39, max_row=43), Reference(ws4, min_col=2, max_col=3, min_row=38, max_row=43), 'F19', 'Mean score')
c3 = bar('Reasons cited (% of answered)', Reference(ws4, min_col=1, min_row=29, max_row=35), Reference(ws4, min_col=3, min_row=28, max_row=35), 'F35', 'Share', True); c3.legend = None

# ================= 6_What-if-Analysis =================
ws6 = sheet('6_What-if-Analysis')
title(ws6, 'What-if Analysis – effect of an intervention package on the AVERAGE AT-RISK student', 'Uses the regression equation from 5_Regression_Report. Blue = editable input / assumption, green = cross-sheet link, black = formula, yellow = key assumption. Effects are model-based associations, not guaranteed causal impacts.')
for col, w in zip('ABCDEFGHI', [40, 16, 16, 16, 16, 16, 16, 16, 40]): ws6.column_dimensions[col].width = w
header_row(ws6, 4, ['Driver', 'Coefficient', 'Base value (at-risk mean)', 'Target change @100% intensity', 'Change applied', 'Scenario value', 'Contribution to score'])
targets = {'money_stress': -1.0, 'workload_stress': -0.5, 'family_support': 0.0, 'teacher_support': 0.0, 'completion_confidence': 1.0, 'attendance_code': 0.5, 'failed_courses_code': -0.5, 'work_hours_code': 0.0}
put(ws6, 'A3', 'Intervention intensity (0% = today, 100% = full package)', f_bold); put(ws6, 'B3', 1.0, f_in, '0%', fill=fill_key)
for j, p in enumerate(preds):
    rr = 5 + j; put(ws6, f'A{rr}', p, border=True)
    ws6[f'B{rr}'] = f'={REG_COEF[p]}'; ws6[f'B{rr}'].font = f_link
    ws6[f'C{rr}'] = f'=AVERAGEIFS({rng(p)},{RISK},1)'; ws6[f'C{rr}'].font = f_link
    put(ws6, f'D{rr}', targets[p], f_in, '+0.00;-0.00;0.00', fill=fill_key)
    ws6[f'E{rr}'] = f'=D{rr}*$B$3'; ws6[f'F{rr}'] = f'=MAX(1,MIN(5,C{rr}+E{rr}))' if p != 'attendance_code' and 'code' not in p else f'=MAX(1,MIN(4,C{rr}+E{rr}))'
    ws6[f'G{rr}'] = f'=B{rr}*F{rr}'
    for c_ in 'BCDEFG': ws6[f'{c_}{rr}'].border = box; ws6[f'{c_}{rr}'].number_format = '0.0000' if c_ in 'BG' else '0.00'
    for c_ in 'EFG': ws6[f'{c_}{rr}'].font = f_norm
put(ws6, 'A14', 'Intercept', border=True); ws6['G14'] = f'={REG_INT}'; ws6['G14'].font = f_link; ws6['G14'].number_format = '0.0000'
put(ws6, 'A15', 'Predicted dropout-thought score – BASE (today)', f_bold, fill=fill_sub); ws6['G15'] = '=G14+SUMPRODUCT(B5:B12,C5:C12)'
put(ws6, 'A16', 'Predicted dropout-thought score – SCENARIO', f_bold, fill=fill_sub); ws6['G16'] = '=SUM(G5:G14)'
put(ws6, 'A17', 'Change in score', f_bold); ws6['G17'] = '=G16-G15'
put(ws6, 'A18', 'Classification boundary (score < 1.5 rounds to "no dropout thoughts")', f_bold); put(ws6, 'G18', 1.5, f_in, '0.00', fill=fill_key)
put(ws6, 'A19', 'Scenario below boundary?', f_bold); ws6['G19'] = '=IF(G16<G18,"YES – no longer at risk","NO – still at risk")'
for q in (15, 16, 17): ws6[f'G{q}'].number_format = '0.000'; ws6[f'G{q}'].font = f_bold
# goal seek record
put(ws6, 'A21', 'GOAL SEEK – record', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
for c_ in 'BCDEFGHI': ws6[f'{c_}21'].fill = fill_sub
put(ws6, 'A22', 'Question: what intensity of the package brings the average at-risk student to the boundary score?', f_norm)
put(ws6, 'A23', 'Data ▸ What-If Analysis ▸ Goal Seek:  Set cell = G16   To value = G18   By changing cell = B3', f_note)
# analytic solution
coefs = {}; Xm = cl[preds]; import statsmodels.api as sm
fit = sm.OLS(cl.dropout_thoughts_code, sm.add_constant(Xm)).fit()
base_vals = cl[cl.dropout_risk==1][preds].mean(); base_score = fit.params['const'] + (fit.params[preds]*base_vals).sum()
delta_per_int = sum(fit.params[p]*targets[p] for p in preds)
solved = (1.5 - base_score)/delta_per_int
put(ws6, 'A24', 'Recorded Goal Seek result: intensity needed', f_bold); put(ws6, 'B24', round(float(solved), 4), f_in, '0.0%', fill=fill_key)
put(ws6, 'C24', '← value Goal Seek returns (solved analytically; the model is linear). Type it into B3 and G16 will show 1.50.', f_note)
put(ws6, 'A25', 'Check: score at that intensity', f_bold)
ws6['B25'] = f'=G15+B24*SUMPRODUCT(B5:B12,D5:D12)'; ws6['B25'].number_format = '0.000'; ws6['B25'].font = f_norm
put(ws6, 'A26', 'Reading: if the value is >100% the package must be stronger than the planned levers to reach the boundary on average.', f_note)
# scenario summary
put(ws6, 'A28', 'SCENARIO SUMMARY TABLE (Scenario Manager equivalent)', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
for c_ in 'BCDEFGHI': ws6[f'{c_}28'].fill = fill_sub
header_row(ws6, 29, ['Change applied to…', 'Current', 'A · Financial aid focus', 'B · Academic support', 'C · Engagement & confidence', 'D · Full package'])
sc = {'money_stress': [0, -1.0, 0, 0, -1.0], 'workload_stress': [0, 0, -0.5, 0, -0.5], 'completion_confidence': [0, 0, 0.5, 1.0, 1.0],
      'attendance_code': [0, 0, 0.5, 0.5, 0.5], 'failed_courses_code': [0, 0, -0.5, 0, -0.5]}
rr = 30
for p, vals in sc.items():
    put(ws6, f'A{rr}', p, border=True)
    for j, v in enumerate(vals[:5]):
        col = 'BCDEF'[j]
        put(ws6, f'{col}{rr}', v, f_in, '+0.00;-0.00;0.00', border=True)
    rr += 1
put(ws6, f'A{rr}', 'Predicted score', f_bold, border=True)
for j in range(5):
    col = 'BCDEF'[j]
    parts = '+'.join(f'{col}{30+k}*{REG_COEF[p]}' for k, p in enumerate(sc))
    ws6[f'{col}{rr}'] = f'=$G$15+{parts}'; ws6[f'{col}{rr}'].number_format = '0.000'; ws6[f'{col}{rr}'].font = f_bold; ws6[f'{col}{rr}'].border = box
put(ws6, f'A{rr+1}', 'Change vs current', f_bold, border=True)
put(ws6, f'A{rr+2}', 'Below 1.5 boundary?', f_bold, border=True)
for j in range(5):
    col = 'BCDEF'[j]
    ws6[f'{col}{rr+1}'] = f'={col}{rr}-$B${rr}'; ws6[f'{col}{rr+1}'].number_format = '+0.000;-0.000;0.000'; ws6[f'{col}{rr+1}'].font = f_norm; ws6[f'{col}{rr+1}'].border = box
    ws6[f'{col}{rr+2}'] = f'=IF({col}{rr}<$G$18,"Yes","No")'; ws6[f'{col}{rr+2}'].font = f_norm; ws6[f'{col}{rr+2}'].border = box
SC_ROW = rr
# two-variable table
t0 = rr + 5
put(ws6, f'A{t0-1}', 'TWO-VARIABLE DATA TABLE – predicted score for (reduction in money_stress) × (gain in completion_confidence)', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
for c_ in 'BCDEFGHI': ws6[f'{c_}{t0-1}'].fill = fill_sub
put(ws6, f'A{t0}', 'Rows: money_stress reduction ↓   |   Columns: completion_confidence gain →', f_note)
gains = [0, 0.5, 1.0, 1.5, 2.0]; reds = [0, 0.5, 1.0, 1.5, 2.0]
for j, g in enumerate(gains): put(ws6, f'{L(2+j)}{t0+1}', g, f_in, '0.0', fill=fill_key, border=True)
for i, rd in enumerate(reds):
    put(ws6, f'A{t0+2+i}', rd, f_in, '0.0', fill=fill_key, border=True)
    for j in range(len(gains)):
        col = L(2+j)
        ws6[f'{col}{t0+2+i}'] = f'=$G$15-$A{t0+2+i}*{REG_COEF["money_stress"]}+{col}${t0+1}*{REG_COEF["completion_confidence"]}'
        ws6[f'{col}{t0+2+i}'].number_format = '0.00'; ws6[f'{col}{t0+2+i}'].font = f_norm; ws6[f'{col}{t0+2+i}'].border = box
put(ws6, f'A{t0+8}', 'Each cell = base score − (row × coef_money_stress) + (column × coef_completion_confidence), i.e. what Data ▸ What-If ▸ Data Table (row input = completion gain, column input = money-stress cut) would return. Cells < 1.5 would classify as "no dropout thoughts".', f_note)

# ================= 7_Solver_Optimization =================
ws7 = sheet('7_Solver_Optimization')
title(ws7, 'Solver – best allocation of a retention budget', 'LINEAR programme. ⚠ Effect-per-$1k and caps in blue are ILLUSTRATIVE ASSUMPTIONS (the survey has no cost data) – replace them with your institution’s pilot/vendor numbers before presenting.')
for col, w in zip('ABCDEFGHI', [34, 18, 18, 18, 18, 18, 18, 18, 30]): ws7.column_dimensions[col].width = w
put(ws7, 'A3', 'Total budget (USD thousands)', f_bold); put(ws7, 'B3', 60, f_in, '0', fill=fill_key)
put(ws7, 'A4', 'Minimum per programme (equity floor, $k)', f_bold); put(ws7, 'B4', 5, f_in, '0', fill=fill_key)
header_row(ws7, 6, ['Programme (decision variable)', 'Spend x ($k) – SOLVER CHANGES', 'Max spend cap ($k)', 'Driver moved', 'Effect per $1k (survey points)', 'Regression coef of driver', 'Direction (+1 raises driver)', 'Score change from programme'])
progs = [('Financial aid / work-study', 'money_stress', -0.02, 30), ('Tutoring & course-recovery', 'failed_courses_code', -0.015, 30),
         ('Attendance coaching', 'attendance_code', 0.02, 30), ('Mentoring & confidence programme', 'completion_confidence', 0.02, 30)]
# solve with linprog to record the optimum Solver would find
cvec = [fit.params[p]*eff for _, p, eff, _ in progs]       # score change per $k (negative = good)
res = linprog(c=cvec, A_ub=[[1]*4], b_ub=[60], bounds=[(5, cap) for *_, cap in progs], method='highs')
for i, (nm, drv, eff, cap) in enumerate(progs):
    rr = 7 + i; put(ws7, f'A{rr}', nm, border=True)
    put(ws7, f'B{rr}', round(float(res.x[i]), 4), f_in, '0.00', fill=fill_key, border=True)
    put(ws7, f'C{rr}', cap, f_in, '0', border=True); put(ws7, f'D{rr}', drv, border=True); put(ws7, f'E{rr}', abs(eff), f_in, '0.000', border=True)
    ws7[f'F{rr}'] = f'={REG_COEF[drv]}'; ws7[f'F{rr}'].font = f_link; ws7[f'F{rr}'].number_format = '0.0000'; ws7[f'F{rr}'].border = box
    put(ws7, f'G{rr}', 1 if eff > 0 else -1, f_in, '0', border=True)
    ws7[f'H{rr}'] = f'=B{rr}*E{rr}*G{rr}*F{rr}'; ws7[f'H{rr}'].number_format = '0.0000'; ws7[f'H{rr}'].font = f_norm; ws7[f'H{rr}'].border = box
put(ws7, 'A11', 'Total spend ($k)', f_bold, border=True); ws7['B11'] = '=SUM(B7:B10)'; ws7['B11'].number_format = '0.00'
put(ws7, 'A13', 'Base predicted score (at-risk average)', f_norm); ws7['B13'] = "='6_What-if-Analysis'!G15"; ws7['B13'].font = f_link; ws7['B13'].number_format = '0.000'
put(ws7, 'A14', 'OBJECTIVE (minimise): predicted score after programmes', f_bold, fill=fill_sub); ws7['B14'] = '=B13+SUM(H7:H10)'; ws7['B14'].number_format = '0.0000'; ws7['B14'].font = f_bold; ws7['B14'].fill = fill_key
put(ws7, 'A15', 'Score reduction achieved', f_bold); ws7['B15'] = '=B13-B14'; ws7['B15'].number_format = '0.0000'
put(ws7, 'A17', 'CONSTRAINT CHECKS', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
put(ws7, 'A18', 'Total spend ≤ budget'); ws7['B18'] = '=IF(B11<=B3+0.0001,"OK","VIOLATED")'
put(ws7, 'A19', 'Every spend ≥ floor'); ws7['B19'] = '=IF(MIN(B7:B10)>=B4-0.0001,"OK","VIOLATED")'
put(ws7, 'A20', 'Every spend ≤ cap'); ws7['B20'] = '=IF(SUMPRODUCT(--(B7:B10>C7:C10+0.0001))=0,"OK","VIOLATED")'
for q in (18, 19, 20): ws7[f'B{q}'].font = f_bold; ws7[f'B{q}'].fill = fill_ok
put(ws7, 'A22', 'SOLVER PARAMETERS (Data ▸ Solver)', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
for i, t in enumerate(['Set Objective: $B$14   To: Min', 'By Changing Variable Cells: $B$7:$B$10', 'Subject to: $B$11 <= $B$3', 'Subject to: $B$7:$B$10 <= $C$7:$C$10', 'Subject to: $B$7:$B$10 >= $B$4',
                       'Make Unconstrained Variables Non-Negative ✔   |   Solving Method: Simplex LP', 'The cells in B7:B10 already hold the optimal solution (found with HiGHS LP in Python); re-running Solver reproduces it.']):
    put(ws7, f'A{23+i}', t, f_norm)
put(ws7, 'A31', 'Interpretation', f_bold)
put(ws7, 'A32', 'With a budget that cannot fund everything, Solver ranks programmes by score reduction per $1k (= |effect| × |coefficient|): mentoring/confidence and tutoring give the most reduction per dollar, so mentoring/confidence takes its cap first, tutoring gets the remaining budget, and financial aid and attendance coaching stay at the equity floor. Revisit once real cost/effect data exist – the ranking is only as good as the assumed effects.', f_norm)
ws7['A32'].alignment = wrap; ws7.merge_cells('A32:H34')
# Solver model stored as sheet-level names so Excel's Solver dialog loads it automatically
nm = lambda n, v: ws7.defined_names.add(DefinedName(n, attr_text=v)) if hasattr(ws7.defined_names, 'add') else ws7.defined_names.__setitem__(n, DefinedName(n, attr_text=v))
q = "'7_Solver_Optimization'!"
for n, v in [('solver_opt', q+'$B$14'), ('solver_typ', '2'), ('solver_val', '0'), ('solver_adj', q+'$B$7:$B$10'), ('solver_num', '3'),
             ('solver_lhs1', q+'$B$11'), ('solver_rel1', '1'), ('solver_rhs1', q+'$B$3'),
             ('solver_lhs2', q+'$B$7:$B$10'), ('solver_rel2', '1'), ('solver_rhs2', q+'$C$7:$C$10'),
             ('solver_lhs3', q+'$B$7:$B$10'), ('solver_rel3', '3'), ('solver_rhs3', q+'$B$4'),
             ('solver_eng', '2'), ('solver_neg', '1'), ('solver_lin', '2')]:
    nm(n, v)

# ================= 8_Data_Dictionary =================
ws8 = sheet('8_Data_Dictionary')
title(ws8, 'Data Dictionary', 'Column meanings are inferred from column names. Cells marked ▶ need the exact option wording from your questionnaire (codes are ordinal: higher number = higher category).')
desc = {
 'timestamp': ('datetime', 'Form submission time (only present for the first 55 rows)', 'datetime'), 'gender': ('text', 'Respondent gender', 'Male / Female / Prefer not to say'),
 'study_year': ('text', 'Current year of study', 'Year 1-3 / Year 4 or above / Short course'), 'origin': ('text', 'Where the student comes from', 'Phnom Penh / Another city / Rural area'),
 'study_style': ('text', 'How the student prefers to study', 'Both / Mostly alone / Mostly in a group'), 'funding_source': ('text', 'Main source paying for studies', 'Family / My own work / Scholarship / Loan or other'),
 'money_stress': ('int 1-5', 'Stress about money (5 = highest)', '1-5'), 'living': ('text', 'Living arrangement', 'Rented room / With family / Dormitory / With relatives'),
 'transport': ('text', 'Usual transport to campus', 'Motorbike / Bus,tuk-tuk,ride-hailing / Walk / Car / Bicycle'), 'family_support': ('int 1-5', 'Perceived family support (5 = strongest)', '1-5'),
 'family_duties': ('int 1-5', 'Family duties/responsibilities load (5 = heaviest)', '1-5'), 'teacher_support': ('int 1-5', 'Perceived teacher support', '1-5'),
 'workload_stress': ('int 1-5', 'Stress from study workload', '1-5'), 'dropout_reason': ('text (multi)', 'Reason(s) the student might leave; multiple answers joined by comma', '7 reasons / Not applicable / Not answered'),
 'completion_confidence': ('int 1-5', 'Confidence of completing the degree', '1-5'), 'age_range_code': ('ordinal 1-4', '▶ Age band', '1-4'),
 'study_hours_code': ('ordinal 1-4', '▶ Weekly self-study hours band', '1-4'), 'attendance_code': ('ordinal 1-4', '▶ Class attendance band (4 = highest, per correlations)', '1-4'),
 'late_submission_code': ('ordinal 1-3', '▶ Frequency of late assignments', '1-3'), 'own_computer_code': ('ordinal 1-3', '▶ Computer access', '1-3'),
 'home_internet_code': ('ordinal 1-4', '▶ Home internet quality', '1-4'), 'screen_hours_code': ('ordinal 1-4', '▶ Daily screen-time band', '1-4'),
 'work_hours_code': ('ordinal 1-4', '▶ Paid-work hours band', '1-4'), 'commute_min_code': ('ordinal 1-4', '▶ Commute time band (not asked in first 55 rows)', '1-4'),
 'parent_education_code': ('ordinal 1-4', '▶ Parents’ education level (not asked in first 55 rows)', '1-4'), 'sleep_hours_code': ('ordinal 1-4', '▶ Sleep hours band', '1-4'),
 'grade_band_code': ('ordinal 1-4', '▶ Grade band (higher = better, per correlations)', '1-4'), 'failed_courses_code': ('ordinal 1-4', '▶ Number of failed courses band', '1-4'),
 'dropout_thoughts_code': ('ordinal 1-4', '▶ Frequency of thinking about dropping out (1 = never)', '1-4'), 'dropout_risk': ('binary', 'TARGET: 1 if dropout_thoughts_code >= 2', '0/1'),
 'reason_money': ('binary', 'Money cited as reason', '0/1'), 'reason_work': ('binary', 'Work cited', '0/1'), 'reason_family': ('binary', 'Family cited', '0/1'),
 'reason_courses_too_difficult': ('binary', 'Courses too difficult cited', '0/1'), 'reason_low_motivation': ('binary', 'Low motivation cited', '0/1'), 'reason_health': ('binary', 'Health cited', '0/1'),
 'reason_other': ('binary', 'Other reason cited', '0/1'), 'reason_without_dropout_thoughts': ('binary', '1 if respondent has no dropout thoughts (reason N/A)', '0/1'),
 'response_id': ('int', 'Surrogate primary key added during cleaning', '1..375'), 'contradiction_flag': ('binary', 'At risk but reason = Not applicable', '0/1'),
 'reason_not_answered': ('binary', 'At-risk respondent skipped reason question', '0/1'), 'early_batch_flag': ('binary', 'Row has a timestamp (first 55 responses)', '0/1'),
 'commute_min_code_imputed': ('binary', 'Value was imputed with mode', '0/1'), 'parent_education_code_imputed': ('binary', 'Value was imputed with mode', '0/1'),
 'response_date': ('date', 'Date part of timestamp', 'date'), 'response_hour': ('int', 'Hour of day', '0-23'), 'stress_index': ('float', 'mean(money_stress, workload_stress, family_duties)', '1-5'),
 'support_index': ('float', 'mean(family_support, teacher_support)', '1-5'), 'risk_label': ('text', 'At Risk / Not At Risk', '2 values'),
 'study_year_order': ('int', 'Short course=0, Year 1..4 = 1..4', '0-4'), 'reason_count': ('int', 'Number of reasons cited', '0-2')}
mb = pd.read_csv(ROOT/'data/cleaned/missing_by_column.csv', index_col=0)
header_row(ws8, 4, ['#', 'Column', 'Type', 'Description / meaning', 'Allowed values', 'Missing BEFORE', 'Missing AFTER', 'Origin'])
for i, cname in enumerate(cols, 1):
    rr = 4 + i; t_, d_, a_ = desc[cname]
    put(ws8, f'A{rr}', i, border=True); put(ws8, f'B{rr}', cname, f_bold, border=True); put(ws8, f'C{rr}', t_, border=True); put(ws8, f'D{rr}', d_, border=True, al=Alignment(wrap_text=True)); put(ws8, f'E{rr}', a_, border=True)
    put(ws8, f'F{rr}', int(mb.at[cname, 'missing_before']) if cname in mb.index else 0, border=True); put(ws8, f'G{rr}', int(mb.at[cname, 'missing_after']) if cname in mb.index else 0, border=True)
    put(ws8, f'H{rr}', 'Raw survey' if cname in raw.columns else 'Derived in cleaning', border=True)
for col, w in zip('ABCDEFGH', [5, 32, 14, 62, 44, 15, 15, 20]): ws8.column_dimensions[col].width = w
ws8.freeze_panes = 'A5'

# ================= 9_Audit_Log =================
ws9 = sheet('9_Audit_Log')
title(ws9, 'Cleaning Audit Log – 6 dimensions of data quality', 'Option B (Python) is the primary workflow – see notebooks/01_data_cleaning.py. Excel formula equivalents are in the gold columns of 2_Cleaned_Data.')
put(ws9, 'A4', 'A. QUALITY DEFECTS AND TRANSFORMATION LOGIC', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
header_row(ws9, 5, ['Step', 'Dimension', 'Column(s)', 'Defect identified', 'Transformation logic (Python / Excel)', 'Rows affected'])
for i, row in enumerate(audit.itertuples(index=False), 6):
    for j, v in enumerate(row): put(ws9, f'{L(j+1)}{i}', v if not isinstance(v, (np.integer,)) else int(v), border=True, al=wrap)
    ws9.row_dimensions[i].height = 58
e = 6 + len(audit) + 1
put(ws9, f'A{e}', 'B. DEFECT COUNT PER DIMENSION', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
header_row(ws9, e+1, ['Dimension', 'Steps logged', 'Result'])
dims = [('Completeness', 'Blank answers → flagged + imputed (median/mode/Unknown); 810 blank cells → 0'), ('Validity', 'Range / domain assertions: 0 violations'),
        ('Accuracy', 'Target recovered for 4 rows; 1 contradiction flagged; dropout_risk ≡ (thoughts ≥ 2) verified'), ('Consistency', 'Whitespace trimmed; 40 multi-answer labels → 27 canonical'),
        ('Uniqueness', 'Surrogate key added; 0 duplicates'), ('Timeliness', 'Timestamps missing for 320 rows – NOT fabricated; batch flag added')]
for i, (dname, res_) in enumerate(dims):
    rr = e + 2 + i; put(ws9, f'A{rr}', dname, f_bold, border=True)
    ws9[f'B{rr}'] = f'=COUNTIF($B$6:$B${5+len(audit)},"*"&A{rr}&"*")'; ws9[f'B{rr}'].font = f_norm; ws9[f'B{rr}'].border = box; put(ws9, f'C{rr}', res_, border=True)
m0 = e + 2 + len(dims) + 1
put(ws9, f'A{m0}', 'C. BEFORE / AFTER VERIFICATION METRICS', Font(name=F, size=11, bold=True, color='1F3864'), fill=fill_sub)
header_row(ws9, m0+1, ['Metric', 'Before (raw)', 'After (cleaned)', 'Source'])
last_orig = cc['reason_without_dropout_thoughts']
live = [('Blank cells excl. timestamp (live count)', f"=COUNTBLANK('1_Raw_Data'!B2:{L(raw.shape[1])}{RN})", f"=COUNTBLANK('2_Cleaned_Data'!C2:{last_orig}{RN})", 'Excel formula COUNTBLANK'),
        ('Blank timestamps (kept blank on purpose)', f"=COUNTBLANK('1_Raw_Data'!A2:A{RN})", f"=COUNTBLANK('2_Cleaned_Data'!B2:B{RN})", 'Excel formula COUNTBLANK'),
        ('Rows in dataset', f"=COUNT('1_Raw_Data'!{rawcol['money_stress']}2:{rawcol['money_stress']}{RN})+COUNTBLANK('1_Raw_Data'!{rawcol['money_stress']}2:{rawcol['money_stress']}{RN})", f"=COUNT('2_Cleaned_Data'!A2:A{RN})", 'Excel formula'),
        ('Rows where Excel re-implementation ≠ Python (should be 0)', '–', f"=COUNTIF('2_Cleaned_Data'!{ec['xl_vs_python_check']}2:{ec['xl_vs_python_check']}{RN},\"CHECK\")", 'Excel formula')]
for i, (lab, b_, a_, s_) in enumerate(live):
    rr = m0 + 2 + i; put(ws9, f'A{rr}', lab, border=True); put(ws9, f'B{rr}', b_ if b_ else '–', f_norm, border=True); put(ws9, f'C{rr}', a_, f_norm, border=True); put(ws9, f'D{rr}', s_, border=True)
rr = m0 + 2 + len(live)
for lab in metrics.index:
    if lab in ('rows', 'columns'): continue
    put(ws9, f'A{rr}', lab.replace('_', ' '), border=True); put(ws9, f'B{rr}', float(metrics.at[lab, 'before']), f_norm, '0.00', border=True); put(ws9, f'C{rr}', float(metrics.at[lab, 'after']), f_norm, '0.00', border=True); put(ws9, f'D{rr}', 'Python profile() in notebook 01', border=True); rr += 1
for col, w in zip('ABCDEF', [26, 26, 38, 60, 80, 14]): ws9.column_dimensions[col].width = w

# ---------- order & save ----------
order = ['1_Raw_Data', '2_Cleaned_Data', '3_Hypothesis Testing', '4_Dashboard', '5_Regression_Report', '6_What-if-Analysis', '7_Solver_Optimization', '8_Data_Dictionary', '9_Audit_Log']
wb._sheets = [wb[n] for n in order]
wb.save(ROOT/'excel/SDF_Final_Project_Workbook.xlsx')
print('saved; goal-seek intensity =', solved, '| base score', base_score, '| solver x =', res.x, 'obj', res.fun)

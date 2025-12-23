import dash
from dash import dcc, html
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output
import plotly.express as px
from helpers import parse_all_logs, calculate_summary, get_color, parse_osu_log

COLORS = {
    "Baremetal": "#CFFFE2",
    "Kubernetes": "#FAEB92",
    
    "background": "#070F2B",
    "text": "#9290C3",
    "card_bg": "#1B1A55",
    
    "grid": "#535C91",
    "breakdown": px.colors.qualitative.Prism
}

ENV_COLOR_MAP = {
    "Baremetal": COLORS["Baremetal"],
    "Kubernetes": COLORS["Kubernetes"],
    "K8s": COLORS["Kubernetes"]
}

df = parse_all_logs()
df_osu = parse_osu_log()
data = calculate_summary(df)

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.LUX])
server = app.server

def create_card(title, value, diff, color="secondary"):
    return dbc.Card(
        dbc.CardBody([
            html.H5(
                title, 
                className="card-title", 
                style={"color": COLORS["text"], "fontSize": "0.9rem", "opacity": "0.8"} 
            ),
            html.H2(
                f"{value}", 
                className="card-text", 
                style={"color": COLORS["text"], "fontWeight": "bold"} 
            ),
            html.Small(f"{diff}", className=f"text-{color}")
        ]),
        class_name="mb-3 shadow-sm",
        style={
            "backgroundColor": COLORS["card_bg"], "border": "none", "borderRadius": "10px", 
            "backgroundImage": """
                radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
            """, 
            "backgroundAttachment": "fixed",
            "backgroundSize": "cover"
        }
    )

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("HPC Benchmark: Kubernetes vs Baremetal",
                className="text-center mt-4 mb-4", style={"color": COLORS["text"], "fontWeight": "700"},),
                width=12)
    ]),
    
    dbc.Row([
        dbc.Col(html.H3("Overall Comparison", className="mt-4 mb-4", style={"color": COLORS["text"]}), width=12)
    ]),
    dbc.Row([
        dbc.Col(create_card("K8s Speed", f"{data['avg_speed_drop']:.1f} %", "Avg slowdown vs Baremetal", get_color(data['avg_speed_drop'])), width=3),
        dbc.Col(create_card("Cost Increase", f"{data['avg_time_increase']:.1f} %", "Avg Loop Time increase", get_color(data['avg_time_increase'], True)), width=3),
        dbc.Col(create_card("Network Overhead", f"{data['avg_comm_k8s']:.1f} %", f"{data['comm_delta_percent']:.1f}% vs Baremetal", get_color(data['avg_comm_k8s'])), width=3),
        dbc.Col(create_card(f"At Max Cores ({df['Cores'].max()})", f"{data['speed_max_core_k8s']:.1f}", f"{data['max_core_perf_gap']:.1f}% vs Baremetal", get_color(data['avg_comm_k8s'])), width = 3),
    ], class_name="mb-4"),
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Performance vs Cores", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='scaling-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=12, lg=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Network Scalability (OSU - 1MB Packets)", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='osu-scaling-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=12, lg=6)
    ]),
    
    dbc.Row([
        dbc.Col(html.H3("Detailed Core Comparison", className="mt-4 mb-4", style={"color": COLORS["text"]}), width=12)
    ]),
    dbc.Row([
        dbc.Col([
            html.Label("Select Core Count:", className="fw-bold", style={"color": COLORS["text"]}),
            dbc.Select(
                id='core-selector',
                options=[
                    {
                        'label': f"{c} Cores", 
                        'value': str(c)
                    } for c in sorted(df['Cores'].unique())
                ],
                value=str(df['Cores'].min()),
                style={
                    "borderRadius": "5px",
                    "backgroundColor": COLORS["card_bg"],
                    "color": COLORS["text"],  
                    "fontWeight": "700",
                    "fontSize": "18px"
                }
            )
        ], style={"color": COLORS["text"]}, width=4, class_name='mb-4')
    ]),
    dbc.Row(id='kpi-cards-row', class_name="mb-4"),
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Performance (Head-to-Head)", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='core-perf-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Core Breakdown (%)", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='core-breakdown-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=6, class_name="mb-4"),
    ]),
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Network Latency Profile (OSU)", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='osu-latency-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Network Bandwidth Profile (OSU)", style={"color": COLORS["text"], "fontWeight": "500"}),
                dbc.CardBody(dcc.Graph(id='osu-bandwidth-graph'))
            ], style={
                "border": "none", "borderRadius": "10px", "backgroundColor": COLORS["card_bg"],
                "backgroundImage": """
                    radial-gradient(at 10% 20%, rgba(146, 144, 195, 0.25) 0px, transparent 50%),
                    radial-gradient(at 90% 10%, rgba(46, 204, 113, 0.20) 0px, transparent 50%),
                    radial-gradient(at 50% 80%, rgba(46, 134, 193, 0.25) 0px, transparent 50%)
                """,
                "backgroundAttachment": "fixed",
                "backgroundSize": "cover"
                }, className="shadow-sm")
        ], width=6)
    ])
], fluid=True, style={"backgroundColor": COLORS["background"], "padding": "20px"})

@app.callback(
    [Output('kpi-cards-row', 'children'),
        Output('scaling-graph', 'figure'), Output('osu-scaling-graph', 'figure'),
        Output('core-perf-graph', 'figure'), Output('core-breakdown-graph', 'figure'), 
        Output('osu-latency-graph', 'figure'), Output('osu-bandwidth-graph', 'figure')],
    [Input('core-selector', 'value')]
)
def update_graphs(selected_core):
    layout_settings = dict(
        margin=dict(l=60, r=20, t=40, b=60),
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Segoe UI, sans-serif", color=COLORS["text"]),
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor=COLORS["grid"])
    )
    
    fig_scaling = px.line(df, x="Cores", y="Timesteps/s", color="Environment",
                            markers=True, title="Performance Scaling",
                            color_discrete_map=ENV_COLOR_MAP)
    fig_scaling.update_layout(**layout_settings)
    
    target_size = 1048576
    df_osu_scaling = df_osu[df_osu['Message Size'] == target_size]
    if df_osu_scaling.empty:
        fig_osu_scaling = px.line(title="No OSU data for 1MB size")
    else:
        fig_osu_scaling = px.line(df_osu_scaling, x="Node Count", y="Latency (us)", color="Environment",
                                    markers=True, title="Latency vs Cores (1MB Pkt)", color_discrete_map=ENV_COLOR_MAP)
    fig_osu_scaling.update_layout(**layout_settings)
    
    selected_core = int(selected_core)
    dff = df[df['Cores'] == selected_core]
    dff_osu_node = df_osu[df_osu['Node Count'] == selected_core]
    dff_osu_node = dff_osu_node.sort_values(by='Message Size')
    
    try:
        bm_row = dff[dff['Environment'] == 'Baremetal'].iloc[0]
        k8s_row = dff[dff['Environment'] == 'Kubernetes'].iloc[0]
        
        speed_bm = bm_row['Timesteps/s']    
        speed_k8s = k8s_row['Timesteps/s']
        speed_delta = ((speed_k8s - speed_bm) / speed_bm) * 100
        
        comm_bm = bm_row['Comm']
        comm_k8s = k8s_row['Comm']
        comm_delta = comm_k8s - comm_bm
    except IndexError:
        speed_bm, speed_k8s, speed_delta = 0, 0, 0
        comm_bm, comm_k8s, comm_delta = 0, 0, 0
        
    cards = [
        dbc.Col(create_card(f"Speed ({selected_core} Cores)", f"{speed_k8s:.1f} ts/s", f"{speed_delta:.2f}% vs Baremetal", get_color(speed_delta))),
        dbc.Col(create_card("Network Overhead (Comm)", f"{comm_k8s:.2f} %", f"{comm_delta:.2f}% absolute increase", get_color(comm_delta, True))),
        dbc.Col(create_card(f"Compute Load (Pair)", f"{k8s_row['Pair']:.1f} %", "Should remain high (>70%)", "info")),
    ]
    
    fig_perf = px.bar(dff, x="Environment", y="Timesteps/s", color="Environment",
                        text_auto='.2s', title=f"Speed at {selected_core} Cores",
                        color_discrete_map=ENV_COLOR_MAP)
    fig_perf.update_layout(**layout_settings)
    
    breakdown_cols = ['Pair', 'Neigh', 'Comm', 'Output', 'Modify', 'Other']
    dff_melted = dff.melt(id_vars=['Environment'], value_vars=breakdown_cols,
                            var_name='Component', value_name='Percentage')
    
    fig_breakdown = px.bar(dff_melted, x='Environment', y='Percentage', color='Component',
                            title='Resource Usage Breakdown', template='none',
                            color_discrete_sequence=COLORS["breakdown"])
    fig_breakdown.update_layout(**layout_settings)
    
    if dff_osu_node.empty:
        fig_osu_lat = px.line(title="No OSU Data for this Node Count")
        fig_osu_bw = px.line(title="No OSU Data for this Node Count")
    else:
        fig_osu_lat = px.line(dff_osu_node, x="Message Size", y="Latency (us)", color="Environment",
                                    log_x=True, log_y=True, markers=True, title=f"Latency Profile @ {selected_core} Cores", color_discrete_map=ENV_COLOR_MAP)
        
        fig_osu_bw = px.line(dff_osu_node, x="Message Size", y="Bandwidth (MB/s)", color="Environment",
                                    log_x=True, markers=True, title=f"Bandwidth Profile @ {selected_core} Cores", color_discrete_map=ENV_COLOR_MAP)
        
    fig_osu_bw.update_layout(**layout_settings)
    fig_osu_lat.update_layout(**layout_settings)
    
    return cards, fig_scaling, fig_osu_scaling, fig_perf, fig_breakdown, fig_osu_lat, fig_osu_bw

if __name__ == '__main__':
    app.run(debug=True)
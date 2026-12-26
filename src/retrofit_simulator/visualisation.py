"""Illustrative Plotly visualisations (not architectural drawings)."""
from __future__ import annotations
import plotly.graph_objects as go


def _box(fig, x0,x1,y0,y1,z0,z1,color,name,opacity=1.0):
    x=[x0,x1,x1,x0,x0,x1,x1,x0]; y=[y0,y0,y1,y1,y0,y0,y1,y1]; z=[z0,z0,z0,z0,z1,z1,z1,z1]
    i=[0,0,0,0,4,4,1,1,2,2,3,3]; j=[1,2,4,3,5,6,5,2,6,3,7,0]; k=[2,3,1,7,6,7,2,6,3,7,4,4]
    fig.add_trace(go.Mesh3d(x=x,y=y,z=z,i=i,j=j,k=k,color=color,opacity=opacity,name=name,showlegend=True,flatshading=True))


def house_energy_figure(result: dict | None = None) -> go.Figure:
    """Rotatable illustrative house with PV, heat pump, battery and flows."""
    fig=go.Figure()
    _box(fig,-3,3,-2,2,0,3.2,'#b56545','Brick house')
    # Roof prism as two sloped mesh planes plus gable triangles.
    fig.add_trace(go.Mesh3d(x=[-3.3,3.3,3.3,-3.3],y=[-2.3, -2.3,0,0],z=[3.2,3.2,5.0,5.0],i=[0,0],j=[1,2],k=[2,3],color='#4a4a52',name='Roof',flatshading=True))
    fig.add_trace(go.Mesh3d(x=[-3.3,3.3,3.3,-3.3],y=[0,0,2.3,2.3],z=[5.0,5.0,3.2,3.2],i=[0,0],j=[1,2],k=[2,3],color='#5a5a64',name='Roof',showlegend=False,flatshading=True))
    # Solar array on front roof slope.
    fig.add_trace(go.Mesh3d(x=[-2.5,2.5,2.5,-2.5],y=[-1.95,-1.95,-0.35,-0.35],z=[3.55,3.55,4.78,4.78],i=[0,0],j=[1,2],k=[2,3],color='#123f67',name='Solar PV',flatshading=True))
    for x in (-1.25,0,1.25):
        fig.add_trace(go.Scatter3d(x=[x,x],y=[-1.95,-0.35],z=[3.57,4.80],mode='lines',line=dict(color='#9fd3ff',width=3),showlegend=False))
    _box(fig,-4.2,-3.3,-1.2,-0.2,0,1.1,'#d9dee3','Air-source heat pump')
    _box(fig,3.35,4.0,0.7,1.35,0,1.5,'#263746','Battery')
    _box(fig,-2.2,-0.8,-2.06,-2.0,0.7,2.0,'#bfe3f2','Windows',0.9)
    _box(fig,0.7,1.7,-2.06,-2.0,0,2.2,'#24425c','Door')
    _box(fig,-5,5,-3.5,3.5,-0.12,0,'#79a86b','Garden / ground')
    # Sun and energy-flow arrows.
    fig.add_trace(go.Scatter3d(x=[-5],y=[-4],z=[7],mode='markers+text',marker=dict(size=18,color='#f6c453'),text=['Sun'],textposition='top center',name='Solar resource'))
    arrows=[((-4.8,-3.8,6.7),(-1.5,-1.2,4.4),'#f6c453','Solar generation'),
            ((-1.5,-1.2,4.4),(3.6,1.0,1.7),'#2e86ab','Charge battery'),
            ((-3.7,-0.7,1.2),(-2.8,-0.7,1.2),'#e4572e','Heat to home'),
            ((3.6,1.0,1.2),(2.8,0.6,1.2),'#2e86ab','Stored electricity')]
    for (x0,y0,z0),(x1,y1,z1),color,name in arrows:
        fig.add_trace(go.Scatter3d(x=[x0,x1],y=[y0,y1],z=[z0,z1],mode='lines',line=dict(color=color,width=7),name=name))
        fig.add_trace(go.Cone(x=[x1],y=[y1],z=[z1],u=[x1-x0],v=[y1-y0],w=[z1-z0],sizemode='absolute',sizeref=0.45,colorscale=[[0,color],[1,color]],showscale=False,showlegend=False))
    labels=['Solar PV','Heat pump','Battery','Illustrative only — not to scale']
    fig.add_trace(go.Scatter3d(x=[0,-3.75,3.7,0],y=[-1.1,-0.7,1.0,-3.2],z=[5.25,1.45,1.85,0.25],mode='text',text=labels,textfont=dict(size=13,color='#17324a'),showlegend=False))
    title='Illustrative 3D retrofit energy-flow view'
    if result:
        title += f"<br><sup>{result.get('option','')}: import {float(result.get('grid_import_kwh',0)):,.0f} kWh/yr · export {float(result.get('grid_export_kwh',0)):,.0f} kWh/yr</sup>"
    fig.update_layout(title=title,height=650,margin=dict(l=0,r=0,t=70,b=0),
        scene=dict(xaxis=dict(visible=False),yaxis=dict(visible=False),zaxis=dict(visible=False),
                   aspectmode='data',camera=dict(eye=dict(x=1.55,y=-1.7,z=1.05))),
        legend=dict(orientation='h',y=-0.02))
    return fig

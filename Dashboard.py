from bs4 import BeautifulSoup
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import warnings

warnings.filterwarnings('ignore')

##Funciones

def formato_numero(valor,prefijo=''):
    for unidad in ['','mil']:
        if valor <1000:
            return f'{prefijo} {valor:.2f} {unidad}'
        valor /= 1000
    return f'{prefijo} {valor:.2f} millones'

st.set_page_config(layout='wide')

st.title("DASHBOARD DE VENTAS 🛒")

url = 'https://ahcamachod.github.io/productos'

response = requests.get(url)
soup = BeautifulSoup(response.text, 'html.parser')
datos = pd.read_json(soup.pre.contents[0])
datos['Fecha de Compra'] = pd.to_datetime(datos['Fecha de Compra'],format='%d/%m/%Y')

## Filtrando por region y por año

regiones_dict = {'Bogotá':'Andina', 'Medellín':'Andina', 'Cali':'Pacífica',
                 'Pereira':'Andina', 'Barranquilla':'Caribe', 'Cartagena':'Caribe',
                 'Cúcuta':'Andina', 'Bucaramanga':'Andina', 'Riohacha':'Caribe','Santa Marta':'Caribe',
                 'Leticia':'Amazónica', 'Pasto':'Andina', 'Manizales':'Andina',
                 'Neiva':'Andina', 'Villavicencio':'Orinoquía','Armenia':'Andina',
                 'Soacha':'Andina','Valledupar':'Caribe', 'Inírida':'Amazónica'}

datos['Región'] = datos['Lugar de Compra'].map(regiones_dict)
datos['Año'] = datos['Fecha de Compra'].dt.year

#Sidebar para la interaccion con la API

regiones = ['Colombia','Caribe','Andina','Pacífica','Orinoquía','Amazónica']

st.sidebar.title('Filtro')
region = st.sidebar.selectbox('Región',regiones)
if region== 'Colombia':
    datos = datos.loc[datos['Región'] != 'Colombia']
else:
    datos = datos.loc[datos['Región'] == region]

todos_anos = st.sidebar.checkbox('Datos de todo el perriodo',value=True)
if todos_anos:
    datos = datos
else:
    ano = st.sidebar.slider('Año',2020,2023)
    datos = datos.loc[datos['Año'] == ano]

filtro_vendedores = st.sidebar.multiselect('Vendedores',datos.Vendedor.unique())
if filtro_vendedores:
    datos = datos[datos['Vendedor'].isin(filtro_vendedores)]

## Creacion de features

fact_ciudades = datos.groupby('Lugar de Compra') [['Precio']].sum()

fact_ciudades = datos.drop_duplicates(subset ='Lugar de Compra')[['Lugar de Compra','lat','lon']].merge(fact_ciudades,left_on='Lugar de Compra', right_index=True).sort_values('Precio',ascending=False)

facturacion_mensual = datos.set_index('Fecha de Compra').groupby(pd.Grouper(freq='ME'))['Precio'].sum().reset_index()

facturacion_mensual['Año'] = facturacion_mensual['Fecha de Compra'].dt.year
facturacion_mensual['Mes'] = facturacion_mensual['Fecha de Compra'].dt.month_name('es')

facturacion_cat=datos.groupby('Categoría del Producto')[['Precio']].sum().sort_values('Precio',ascending=False)

##Creacion de ventas

ventas_estado = pd.DataFrame(datos.groupby('Lugar de Compra')['Precio'].count())
ventas_estado = datos.drop_duplicates(subset='Lugar de Compra')[['Lugar de Compra','lat','lon']].merge(ventas_estado,left_on='Lugar de Compra', right_index=True).sort_values('Precio', ascending=False)

##Creacion de ventas mensual

ventas_mensual = pd.DataFrame(datos.set_index('Fecha de Compra').groupby(pd.Grouper(freq='ME'))['Precio'].count()).reset_index()
ventas_mensual['Año'] = ventas_mensual['Fecha de Compra'].dt.year
ventas_mensual['Mes'] = ventas_mensual['Fecha de Compra'].dt.month_name()

##Creacion de ventas por categoria de producto

ventas_categorias = pd.DataFrame(datos.groupby('Categoría del Producto')['Precio'].count().sort_values(ascending=False))

##Cracion de vendedores

vendedores = pd.DataFrame(datos.groupby('Vendedor')['Precio'].agg(['sum','count']))

##Creacion de graficos

fig_fact = px.scatter_geo(fact_ciudades, lat='lat', lon='lon', scope='south america',
                          size='Precio',template='seaborn',hover_name='Lugar de Compra', 
                          hover_data={'lat':False,'lon':False},title='Facturacion por ciudad')

fig_fact.update_geos(fitbounds="locations")

fig_facturacion_mensual = px.line(facturacion_mensual, x='Mes',y='Precio',markers=True, range_y=(0,facturacion_mensual.max()),color='Año', line_dash='Año', title = 'Facturacion mensual')

fig_facturacion_mensual.update_layout(yaxis_title='Facturacion')

fig_facturacion_ciudades = px.bar(fact_ciudades.head(),x='Lugar de Compra', y='Precio', text_auto=True, title='Top ciuades(Facturacion)')

fig_facturacion_ciudades.update_layout(yaxis_title='Facturacion')

fig_facturacion_cat=px.bar(facturacion_cat, text_auto=True, title='Facturacion por categoria')

fig_facturacion_cat.update_layout(yaxis_title='Facturacion')

fig_mapa_ventas = px.scatter_geo(ventas_estado, lat='lat', lon='lon',scope='south america', template='seaborn', size='Precio', hover_name='Lugar de Compra', hover_data={'lat':False, 'lon':False}, title='Ventas por estado')

fig_mapa_ventas.update_geos(fitbounds="locations")

fig_ventas_mensual = px.line(ventas_mensual, x='Mes', y='Precio', markers=True, range_y=(0, ventas_mensual.max()), color='Año',line_dash='Año', title='Cantidad de ventas mensual')

fig_ventas_mensual.update_layout(yaxis_title='Cantidad de ventas')

fig_ventas_estados = px.bar(ventas_estado.head(), x='Lugar de Compra', y='Precio', text_auto=True, title='Top 5 estados')

fig_ventas_estados.update_layout(yaxis_title='Cantidad de ventas')

fig_ventas_categorias = px.bar(ventas_categorias, text_auto=True, title='Ventas por categorias')

fig_ventas_categorias.update_layout(showlegend=False, yaxis_title='Cantidad de ventas')
####

tab1,tab2,tab3 = st.tabs(['Facturacion','Cantidad de ventas','Vendedores'])

with tab1:
    col1,col2 = st.columns(2)

with col1:
    st.metric('Facturacion',formato_numero(datos['Precio'].sum(), 'COP'))
    st.plotly_chart(fig_fact,use_container_width=True)
    st.plotly_chart(fig_facturacion_ciudades,use_container_width=True)

with col2:
    st.metric('Cantidad de ventas',formato_numero(datos.shape[0]))
    st.plotly_chart(fig_facturacion_mensual,use_container_width=True)
    st.plotly_chart(fig_facturacion_cat,use_container_width=True)

with tab2:
    col1,col2 = st.columns(2)

with col1:
    st.metric('Facturacion',formato_numero(datos['Precio'].sum(), 'COP'))
    st.plotly_chart(fig_mapa_ventas, use_container_width=True)
    st.plotly_chart(fig_ventas_estados, use_container_width=True)

with col2:
    st.metric('Cantidad de ventas',formato_numero(datos.shape[0]))
    st.plotly_chart(fig_ventas_mensual, use_container_width=True)
    st.plotly_chart(fig_ventas_categorias, use_container_width=True)

with tab3:
    ct_vendedores = st.number_input('Cantidad de vendedores',2,10,5)
    col1,col2 = st.columns(2)

with col1:
    st.metric('Facturacion',formato_numero(datos['Precio'].sum(), 'COP'))
    fig_facturacion_vendedores = px.bar(vendedores[['sum']].sort_values('sum').head(ct_vendedores),x='sum', y=vendedores[['sum']].sort_values('sum').head(ct_vendedores).index, text_auto=True, title=f'Top{ct_vendedores} vendedores (Facturacion)')
    st.plotly_chart(fig_facturacion_vendedores)

with col2:
    st.metric('Cantidad de ventas',formato_numero(datos.shape[0]))
    fig_cantidad_ventas = px.bar(vendedores[['count']].sort_values('count').head(ct_vendedores),x='count', y=vendedores[['count']].sort_values('count').head(ct_vendedores).index, text_auto=True, title=f'Top{ct_vendedores} vendedores (Cantidad de ventas)')
    st.plotly_chart(fig_cantidad_ventas)


#st.dataframe(datos)
from datetime import datetime, timedelta
import FreeSimpleGUI as sg
import json
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

HISTORICO_FILE = 'historico_energia.json'
INPUTS_FILE = 'inputs_salvos.json'


class DivisorEnergia:
    def __init__(self, valor_total, consumo_total_kwh, consumo_anterior_ac,
                 consumo_atual_ac, data_inicio_str, data_fim_str,
                 meninos_presentes=None, data_inicio_ferias_str=None,
                 ventiladores_60w=2, ventiladores_140w=1, horas_ventiladores=12):
        self.valor_total = valor_total
        self.consumo_total_kwh = consumo_total_kwh
        self.consumo_anterior_ac = consumo_anterior_ac
        self.consumo_atual_ac = consumo_atual_ac
        self.data_inicio_str = data_inicio_str
        self.data_fim_str = data_fim_str
        self.meninos_presentes = meninos_presentes if meninos_presentes else [
            'Daniel', 'Francinaldo', 'Luciano']
        self.data_inicio_ferias_str = data_inicio_ferias_str

        self.data_inicio = datetime.strptime(data_inicio_str, "%d/%m/%Y")
        self.data_fim = datetime.strptime(data_fim_str, "%d/%m/%Y")

        if data_inicio_ferias_str:
            self.data_inicio_ferias = datetime.strptime(
                data_inicio_ferias_str, "%d/%m/%Y")
        else:
            self.data_inicio_ferias = None

        self.HORAS_VENTILADORES = horas_ventiladores
        self.POTENCIA_VENTILADOR_60W = 0.06
        self.POTENCIA_VENTILADOR_140W = 0.14
        self.QTD_VENTILADORES_60W = ventiladores_60w
        self.QTD_VENTILADORES_140W = ventiladores_140w
        self.qtd_meninos = len(self.meninos_presentes)

    def obter_dias_uteis_periodo(self, data_inicio=None, data_fim=None):
        if data_inicio is None:
            data_inicio = self.data_inicio
        if data_fim is None:
            data_fim = self.data_fim

        dias_uteis = 0
        data_atual = data_inicio

        while data_atual <= data_fim:
            if data_atual.weekday() < 5:
                dias_uteis += 1
            data_atual += timedelta(days=1)

        return dias_uteis

    def calcular_consumos(self):
        dias_uteis_periodo_completo = self.obter_dias_uteis_periodo()
        consumo_ac_periodo = self.consumo_atual_ac - self.consumo_anterior_ac

        consumo_ventiladores_dia = (
            (self.POTENCIA_VENTILADOR_60W * self.QTD_VENTILADORES_60W +
             self.POTENCIA_VENTILADOR_140W * self.QTD_VENTILADORES_140W) * self.HORAS_VENTILADORES
        )

        if self.data_inicio_ferias:
            data_fim_ventiladores = min(
                self.data_inicio_ferias - timedelta(days=1), self.data_fim)
            dias_uteis_ventiladores = self.obter_dias_uteis_periodo(
                self.data_inicio, data_fim_ventiladores)
        else:
            dias_uteis_ventiladores = dias_uteis_periodo_completo

        consumo_ventiladores_periodo = consumo_ventiladores_dia * dias_uteis_ventiladores
        consumo_casa = self.consumo_total_kwh - \
            consumo_ac_periodo - consumo_ventiladores_periodo

        return {
            'dias_uteis_completo': dias_uteis_periodo_completo,
            'dias_uteis_ventiladores': dias_uteis_ventiladores,
            'consumo_ac': consumo_ac_periodo,
            'consumo_ventiladores': consumo_ventiladores_periodo,
            'consumo_casa': consumo_casa
        }

    def calcular_valores(self):
        consumos = self.calcular_consumos()

        preco_por_kwh = self.valor_total / self.consumo_total_kwh

        valor_ac = consumos['consumo_ac'] * preco_por_kwh
        valor_ventiladores = consumos['consumo_ventiladores'] * preco_por_kwh
        valor_casa = consumos['consumo_casa'] * preco_por_kwh
        valor_casa_por_pessoa = valor_casa / 5

        valor_casal = valor_ac + (2 * valor_casa_por_pessoa)
        valor_ventilador_por_menino = valor_ventiladores / 3
        valor_por_menino = valor_casa_por_pessoa + valor_ventilador_por_menino

        return {
            'preco_por_kwh': preco_por_kwh,
            'valor_ac': valor_ac,
            'valor_ventiladores': valor_ventiladores,
            'valor_casa': valor_casa,
            'valor_casal': valor_casal,
            'valor_por_menino': valor_por_menino,
            'consumos': consumos
        }

    def gerar_relatorio_whatsapp(self):
        valores = self.calcular_valores()

        info_ferias = ""
        if self.data_inicio_ferias_str:
            info_ferias = f"\n🌴 *Férias dos meninos a partir de:* {self.data_inicio_ferias_str}"

        total_verificacao = valores['valor_casal'] + \
            (3 * valores['valor_por_menino'])

        resultado = f"""💡 *DIVISÃO DA CONTA DE ENERGIA* 💡

📅 *Período:* {self.data_inicio_str} a {self.data_fim_str}{info_ferias}
👥 *Meninos presentes:* {self.qtd_meninos} (ventiladores: {self.QTD_VENTILADORES_60W}x60W + {self.QTD_VENTILADORES_140W}x140W)
📋 *Dias úteis (período completo):* {valores['consumos']['dias_uteis_completo']} dias
📋 *Dias úteis (ventiladores):* {valores['consumos']['dias_uteis_ventiladores']} dias
💰 *Conta total:* R$ {self.valor_total:.2f}

📊 *CONSUMO DETALHADO:*
❄️ Ar-condicionado: {valores['consumos']['consumo_ac']:.2f} kWh
🌪️ Ventiladores: {valores['consumos']['consumo_ventiladores']:.2f} kWh  
🏠 Casa (comum): {valores['consumos']['consumo_casa']:.2f} kWh
⚡ Preço/kWh: R$ {valores['preco_por_kwh']:.4f}

💵 *VALORES POR CATEGORIA:*
❄️ Ar-condicionado: R$ {valores['valor_ac']:.2f}
🌪️ Ventiladores (÷3): R$ {valores['valor_ventiladores']:.2f}
🏠 Casa (÷5): R$ {valores['valor_casa']:.2f}

💵 *QUANTO CADA UM PAGA:*
👥 *Jean e Karielly:* R$ {valores['valor_casal']:.2f}
👤 *Daniel:* R$ {valores['valor_por_menino']:.2f}
👤 *Francinaldo:* R$ {valores['valor_por_menino']:.2f}
👤 *Luciano:* R$ {valores['valor_por_menino']:.2f}

✅ *Verificação:* R$ {total_verificacao:.2f}"""

        return resultado

    def to_dict(self):
        valores = self.calcular_valores()
        return {
            'data_fim': self.data_fim_str,
            'data_inicio': self.data_inicio_str,
            'valor_total': self.valor_total,
            'consumo_total_kwh': self.consumo_total_kwh,
            'preco_kwh': valores['preco_por_kwh'],
            'consumo_ac': valores['consumos']['consumo_ac'],
            'consumo_ventiladores': valores['consumos']['consumo_ventiladores'],
            'consumo_casa': valores['consumos']['consumo_casa'],
            'valor_casal': valores['valor_casal'],
            'meninos_presentes': self.meninos_presentes,
            'timestamp': datetime.now().isoformat()
        }


def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        with open(HISTORICO_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def salvar_historico(historico):
    with open(HISTORICO_FILE, 'w', encoding='utf-8') as f:
        json.dump(historico, f, ensure_ascii=False, indent=2)


def adicionar_ao_historico(dados):
    historico = carregar_historico()
    chave = dados['data_fim']
    historico = [h for h in historico if h['data_fim'] != chave]
    historico.append(dados)
    historico.sort(key=lambda x: datetime.strptime(x['data_fim'], "%d/%m/%Y"))
    salvar_historico(historico)


def carregar_inputs():
    if os.path.exists(INPUTS_FILE):
        with open(INPUTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def salvar_inputs(valores):
    with open(INPUTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(valores, f, ensure_ascii=False, indent=2)


def criar_grafico_preco_kwh(canvas_elem):
    historico = carregar_historico()
    if not historico:
        return None

    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#1a1a2e')

    datas = [h['data_fim'] for h in historico]
    precos = [h['preco_kwh'] for h in historico]

    ax.plot(datas, precos, marker='o',
            color='#00ffcc', linewidth=2, markersize=8)
    ax.fill_between(datas, precos, alpha=0.3, color='#00ffcc')

    for i, (d, p) in enumerate(zip(datas, precos)):
        ax.annotate(f'R$ {p:.4f}', (d, p), textcoords="offset points",
                    xytext=(0, 10), ha='center', fontsize=8, color='white')

    ax.set_xlabel('Período', color='white', fontsize=10)
    ax.set_ylabel('Preço kWh (R$)', color='white', fontsize=10)
    ax.set_title('Evolução do Preço do kWh', color='#00ffcc',
                 fontsize=14, fontweight='bold')
    ax.tick_params(colors='white', labelsize=8)
    ax.grid(True, alpha=0.3, color='gray')

    for spine in ax.spines.values():
        spine.set_color('gray')

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    return fig


def criar_grafico_consumo(canvas_elem):
    historico = carregar_historico()
    if not historico:
        return None

    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#1a1a2e')

    datas = [h['data_fim'] for h in historico]
    consumo_total = [h['consumo_total_kwh'] for h in historico]
    consumo_ac = [h['consumo_ac'] for h in historico]

    x = range(len(datas))
    width = 0.35

    bars1 = ax.bar([i - width/2 for i in x], consumo_total,
                   width, label='Total', color='#00d4aa')
    bars2 = ax.bar([i + width/2 for i in x], consumo_ac,
                   width, label='AC', color='#ff6b6b')

    ax.set_xlabel('Período', color='white', fontsize=10)
    ax.set_ylabel('Consumo (kWh)', color='white', fontsize=10)
    ax.set_title('Consumo Mensal', color='#00ffcc',
                 fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(datas, rotation=45, ha='right')
    ax.tick_params(colors='white', labelsize=8)
    ax.legend(facecolor='#1a1a2e', labelcolor='white')
    ax.grid(True, alpha=0.3, color='gray', axis='y')

    for spine in ax.spines.values():
        spine.set_color('gray')

    plt.tight_layout()

    return fig


def criar_grafico_valor_conta(canvas_elem):
    historico = carregar_historico()
    if not historico:
        return None

    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor('#1a1a2e')
    ax.set_facecolor('#1a1a2e')

    datas = [h['data_fim'] for h in historico]
    valores = [h['valor_total'] for h in historico]

    ax.plot(datas, valores, marker='s',
            color='#ffcc00', linewidth=2, markersize=8)
    ax.fill_between(datas, valores, alpha=0.3, color='#ffcc00')

    for i, (d, v) in enumerate(zip(datas, valores)):
        ax.annotate(f'R$ {v:.2f}', (d, v), textcoords="offset points",
                    xytext=(0, 10), ha='center', fontsize=8, color='white')

    ax.set_xlabel('Período', color='white', fontsize=10)
    ax.set_ylabel('Valor (R$)', color='white', fontsize=10)
    ax.set_title('Valor da Conta', color='#00ffcc',
                 fontsize=14, fontweight='bold')
    ax.tick_params(colors='white', labelsize=8)
    ax.grid(True, alpha=0.3, color='gray')

    for spine in ax.spines.values():
        spine.set_color('gray')

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    return fig


def draw_figure(canvas, figure):
    if figure is None:
        return None
    figure_canvas_agg = FigureCanvasTkAgg(figure, canvas)
    figure_canvas_agg.draw()
    figure_canvas_agg.get_tk_widget().pack(side='top', fill='both', expand=1)
    return figure_canvas_agg


def delete_figure(figure_canvas_agg):
    if figure_canvas_agg:
        figure_canvas_agg.get_tk_widget().destroy()
        plt.close('all')


def criar_interface():
    sg.theme('DarkTeal9')

    col_dados = [
        [sg.Text('💰 DADOS DA CONTA', font=(
            'Segoe UI', 12, 'bold'), text_color='#00d4aa')],
        [sg.HorizontalSeparator()],
        [sg.Text('Valor Total (R$):', size=(18, 1)),
         sg.Input(key='-VALOR-', size=(18, 1))],
        [sg.Text('Consumo Total (kWh):', size=(18, 1)),
         sg.Input(key='-CONSUMO-', size=(18, 1))],
        [sg.Text('Leitura Anterior AC:', size=(18, 1)),
         sg.Input(key='-AC_ANT-', size=(18, 1))],
        [sg.Text('Leitura Atual AC:', size=(18, 1)),
         sg.Input(key='-AC_ATUAL-', size=(18, 1))],
        [sg.Text('')],
        [sg.Text('📅 PERÍODO', font=('Segoe UI', 12, 'bold'), text_color='#00d4aa')],
        [sg.HorizontalSeparator()],
        [sg.Text('Data Início:', size=(18, 1)),
         sg.Input(key='-DATA_INI-', size=(18, 1))],
        [sg.Text('Data Fim:', size=(18, 1)), sg.Input(
            key='-DATA_FIM-', size=(18, 1))],
        [sg.Text('Data Início Férias:', size=(18, 1)),
         sg.Input(key='-DATA_FERIAS-', size=(18, 1))],
    ]

    col_config = [
        [sg.Text('👥 MENINOS PRESENTES', font=(
            'Segoe UI', 12, 'bold'), text_color='#00d4aa')],
        [sg.HorizontalSeparator()],
        [sg.Checkbox('Daniel', key='-DANIEL-', default=True)],
        [sg.Checkbox('Francinaldo', key='-FRANCINALDO-', default=True)],
        [sg.Checkbox('Luciano', key='-LUCIANO-', default=True)],
        [sg.Text('')],
        [sg.Text('🌪️ VENTILADORES', font=(
            'Segoe UI', 12, 'bold'), text_color='#00d4aa')],
        [sg.HorizontalSeparator()],
        [sg.Text('Qtd 60W:', size=(12, 1)), sg.Spin(
            [i for i in range(0, 6)], initial_value=2, key='-VENT_60W-', size=(8, 1))],
        [sg.Text('Qtd 140W:', size=(12, 1)), sg.Spin(
            [i for i in range(0, 6)], initial_value=1, key='-VENT_140W-', size=(8, 1))],
        [sg.Text('Horas/dia:', size=(12, 1)), sg.Spin([i for i in range(1, 25)],
                                                      initial_value=12, key='-HORAS_VENT-', size=(8, 1))],
    ]

    tab_calculo = [
        [sg.Column(col_dados, vertical_alignment='top', expand_x=True), sg.VerticalSeparator(),
         sg.Column(col_config, vertical_alignment='top', expand_x=True)],
        [sg.HorizontalSeparator()],
        [sg.Button('📊 Calcular', key='-CALCULAR-', size=(12, 1), button_color=('#000000', '#00d4aa')),
         sg.Button('💾 Salvar', key='-SALVAR-', size=(10, 1),
                   button_color=('#000000', '#00aaff')),
         sg.Button('📋 Copiar', key='-COPIAR-', size=(10, 1),
                   button_color=('#000000', '#ffcc00')),
         sg.Button('🔄 Próx. Leitura', key='-PROX_LEITURA-',
                   size=(14, 1), button_color=('#000000', '#ff9900')),
         sg.Button('🗑️ Limpar', key='-LIMPAR-', size=(10, 1), button_color=('#ffffff', '#666666'))],
        [sg.Multiline(key='-RESULTADO-', size=(80, 16), font=('Consolas', 10),
                      disabled=True, background_color='#1a1a2e', text_color='#ffffff', expand_x=True)],
    ]

    tab_graficos = [
        [sg.Text('Selecione o gráfico:', font=('Segoe UI', 11)),
         sg.Combo(['Preço kWh', 'Consumo Mensal', 'Valor da Conta'],
                  default_value='Preço kWh', key='-GRAFICO_TIPO-', enable_events=True, size=(20, 1)),
         sg.Button('🔄 Atualizar', key='-ATUALIZAR_GRAFICO-', button_color=('#000000', '#00d4aa'))],
        [sg.Canvas(key='-CANVAS-', size=(640, 440),
                   background_color='#1a1a2e')],
    ]

    tab_historico = [
        [sg.Text('📜 HISTÓRICO DE CONTAS', font=(
            'Segoe UI', 12, 'bold'), text_color='#00d4aa')],
        [sg.Table(values=[], headings=['Data Fim', 'Valor (R$)', 'Consumo (kWh)', 'Preço kWh'],
                  key='-TABELA_HIST-', auto_size_columns=False,
                  col_widths=[15, 15, 15, 15], num_rows=20,
                  background_color='#1a1a2e', text_color='white',
                  header_background_color='#00d4aa', header_text_color='black',
                  justification='center', enable_events=True, expand_x=True)],
        [sg.Button('🗑️ Excluir Selecionado', key='-EXCLUIR_HIST-',
                   button_color=('#ffffff', '#ff6b6b'))],
    ]

    layout = [
        [sg.Text('⚡ DIVISOR DE ENERGIA ⚡', font=('Segoe UI', 18, 'bold'),
                 text_color='#00ffcc', justification='center', expand_x=True)],
        [sg.TabGroup([[
            sg.Tab('Cálculo', tab_calculo),
            sg.Tab('Gráficos', tab_graficos),
            sg.Tab('Histórico', tab_historico)
        ]], key='-TABS-', enable_events=True, expand_x=True)],
    ]

    return sg.Window('Divisor de Energia', layout, finalize=True, font=('Segoe UI', 10))


def atualizar_tabela_historico(window):
    historico = carregar_historico()
    dados = [[h['data_fim'], f"{h['valor_total']:.2f}", f"{h['consumo_total_kwh']:.2f}", f"{h['preco_kwh']:.4f}"]
             for h in historico]
    window['-TABELA_HIST-'].update(values=dados)


def preencher_inputs(window, inputs):
    if inputs:
        window['-VALOR-'].update(inputs.get('valor', ''))
        window['-CONSUMO-'].update(inputs.get('consumo', ''))
        window['-AC_ANT-'].update(inputs.get('ac_ant', ''))
        window['-AC_ATUAL-'].update(inputs.get('ac_atual', ''))
        window['-DATA_INI-'].update(inputs.get('data_ini', ''))
        window['-DATA_FIM-'].update(inputs.get('data_fim', ''))
        window['-DATA_FERIAS-'].update(inputs.get('data_ferias', ''))
        window['-DANIEL-'].update(inputs.get('daniel', True))
        window['-FRANCINALDO-'].update(inputs.get('francinaldo', True))
        window['-LUCIANO-'].update(inputs.get('luciano', True))
        window['-VENT_60W-'].update(inputs.get('vent_60w', 2))
        window['-VENT_140W-'].update(inputs.get('vent_140w', 1))
        window['-HORAS_VENT-'].update(inputs.get('horas_vent', 12))


def coletar_inputs(values):
    return {
        'valor': values['-VALOR-'],
        'consumo': values['-CONSUMO-'],
        'ac_ant': values['-AC_ANT-'],
        'ac_atual': values['-AC_ATUAL-'],
        'data_ini': values['-DATA_INI-'],
        'data_fim': values['-DATA_FIM-'],
        'data_ferias': values['-DATA_FERIAS-'],
        'daniel': values['-DANIEL-'],
        'francinaldo': values['-FRANCINALDO-'],
        'luciano': values['-LUCIANO-'],
        'vent_60w': values['-VENT_60W-'],
        'vent_140w': values['-VENT_140W-'],
        'horas_vent': values['-HORAS_VENT-']
    }


def main():
    window = criar_interface()
    figure_canvas_agg = None
    ultimo_divisor = None

    inputs_salvos = carregar_inputs()
    preencher_inputs(window, inputs_salvos)
    atualizar_tabela_historico(window)

    while True:
        event, values = window.read()

        if event == sg.WIN_CLOSED:
            break

        if event == '-CALCULAR-':
            try:
                meninos = []
                if values['-DANIEL-']:
                    meninos.append('Daniel')
                if values['-FRANCINALDO-']:
                    meninos.append('Francinaldo')
                if values['-LUCIANO-']:
                    meninos.append('Luciano')

                data_ferias = values['-DATA_FERIAS-'].strip(
                ) if values['-DATA_FERIAS-'].strip() else None

                ultimo_divisor = DivisorEnergia(
                    valor_total=float(values['-VALOR-'].replace(',', '.')),
                    consumo_total_kwh=float(
                        values['-CONSUMO-'].replace(',', '.')),
                    consumo_anterior_ac=float(
                        values['-AC_ANT-'].replace(',', '.')),
                    consumo_atual_ac=float(
                        values['-AC_ATUAL-'].replace(',', '.')),
                    data_inicio_str=values['-DATA_INI-'],
                    data_fim_str=values['-DATA_FIM-'],
                    meninos_presentes=meninos,
                    data_inicio_ferias_str=data_ferias,
                    ventiladores_60w=int(values['-VENT_60W-']),
                    ventiladores_140w=int(values['-VENT_140W-']),
                    horas_ventiladores=int(values['-HORAS_VENT-'])
                )

                resultado = ultimo_divisor.gerar_relatorio_whatsapp()
                window['-RESULTADO-'].update(resultado)

                salvar_inputs(coletar_inputs(values))

            except ValueError as e:
                sg.popup_error(f'Erro nos dados: {e}', title='Erro')
            except Exception as e:
                sg.popup_error(f'Erro: {e}', title='Erro')

        if event == '-SALVAR-':
            if ultimo_divisor:
                adicionar_ao_historico(ultimo_divisor.to_dict())
                atualizar_tabela_historico(window)
                sg.popup_quick_message(
                    'Salvo no histórico!', background_color='#00aaff', text_color='#000000')
            else:
                sg.popup('Calcule primeiro antes de salvar!', title='Aviso')

        if event == '-COPIAR-':
            texto = window['-RESULTADO-'].get()
            if texto:
                sg.clipboard_set(texto)
                sg.popup_quick_message(
                    'Copiado!', background_color='#00d4aa', text_color='#000000')

        if event == '-PROX_LEITURA-':
            ac_atual = values['-AC_ATUAL-']
            data_fim = values['-DATA_FIM-']
            if ac_atual:
                window['-AC_ANT-'].update(ac_atual)
                window['-AC_ATUAL-'].update('')
            if data_fim:
                window['-DATA_INI-'].update(data_fim)
                window['-DATA_FIM-'].update('')
            window['-VALOR-'].update('')
            window['-CONSUMO-'].update('')
            window['-DATA_FERIAS-'].update('')
            window['-RESULTADO-'].update('')
            ultimo_divisor = None
            salvar_inputs(coletar_inputs(values))
            sg.popup_quick_message(
                'Pronto para próxima leitura!', background_color='#ff9900', text_color='#000000')

        if event == '-LIMPAR-':
            window['-VALOR-'].update('')
            window['-CONSUMO-'].update('')
            window['-AC_ANT-'].update('')
            window['-AC_ATUAL-'].update('')
            window['-DATA_INI-'].update('')
            window['-DATA_FIM-'].update('')
            window['-DATA_FERIAS-'].update('')
            window['-DANIEL-'].update(True)
            window['-FRANCINALDO-'].update(True)
            window['-LUCIANO-'].update(True)
            window['-VENT_60W-'].update(2)
            window['-VENT_140W-'].update(1)
            window['-HORAS_VENT-'].update(12)
            window['-RESULTADO-'].update('')
            ultimo_divisor = None

        if event in ('-ATUALIZAR_GRAFICO-', '-GRAFICO_TIPO-', '-TABS-'):
            delete_figure(figure_canvas_agg)

            tipo = values['-GRAFICO_TIPO-']
            canvas_elem = window['-CANVAS-'].TKCanvas

            if tipo == 'Preço kWh':
                fig = criar_grafico_preco_kwh(canvas_elem)
            elif tipo == 'Consumo Mensal':
                fig = criar_grafico_consumo(canvas_elem)
            else:
                fig = criar_grafico_valor_conta(canvas_elem)

            if fig:
                figure_canvas_agg = draw_figure(canvas_elem, fig)
            else:
                sg.popup('Nenhum dado no histórico ainda!', title='Aviso')

        if event == '-EXCLUIR_HIST-':
            if values['-TABELA_HIST-']:
                idx = values['-TABELA_HIST-'][0]
                historico = carregar_historico()
                if 0 <= idx < len(historico):
                    del historico[idx]
                    salvar_historico(historico)
                    atualizar_tabela_historico(window)
                    sg.popup_quick_message(
                        'Registro excluído!', background_color='#ff6b6b', text_color='white')

    delete_figure(figure_canvas_agg)
    window.close()


if __name__ == "__main__":
    main()

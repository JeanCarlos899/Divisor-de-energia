from datetime import datetime, timedelta


class DivisorEnergia:
    def __init__(self, valor_total, consumo_total_kwh, consumo_anterior_ac,
                 consumo_atual_ac, data_inicio_str, data_fim_str,
                 meninos_ferias=False, data_inicio_ferias_str=None):
        """
        Inicializa o divisor de energia com os dados da conta

        Args:
            valor_total (float): Valor total da conta em R$
            consumo_total_kwh (float): Consumo total da conta em kWh
            consumo_anterior_ac (float): Leitura anterior do ar-condicionado em kWh
            consumo_atual_ac (float): Leitura atual do ar-condicionado em kWh
            data_inicio_str (str): Data de início no formato DD/MM/AAAA
            data_fim_str (str): Data de fim no formato DD/MM/AAAA
            meninos_ferias (bool): Se os meninos estão de férias
            data_inicio_ferias_str (str): Data de início das férias no formato DD/MM/AAAA
        """
        self.valor_total = valor_total
        self.consumo_total_kwh = consumo_total_kwh
        self.consumo_anterior_ac = consumo_anterior_ac
        self.consumo_atual_ac = consumo_atual_ac
        self.data_inicio_str = data_inicio_str
        self.data_fim_str = data_fim_str
        self.meninos_ferias = meninos_ferias
        self.data_inicio_ferias_str = data_inicio_ferias_str

        # Converter strings para datetime
        self.data_inicio = datetime.strptime(data_inicio_str, "%d/%m/%Y")
        self.data_fim = datetime.strptime(data_fim_str, "%d/%m/%Y")

        if meninos_ferias and data_inicio_ferias_str:
            self.data_inicio_ferias = datetime.strptime(
                data_inicio_ferias_str, "%d/%m/%Y")
        else:
            self.data_inicio_ferias = None

        # Constantes dos ventiladores
        self.HORAS_VENTILADORES = 12  # 12 horas por dia
        self.POTENCIA_VENTILADOR_60W = 0.06  # 60W em kW
        self.POTENCIA_VENTILADOR_140W = 0.14  # 140W em kW
        self.QTD_VENTILADORES_60W = 2
        self.QTD_VENTILADORES_140W = 1

    def obter_dias_uteis_periodo(self, data_inicio=None, data_fim=None):
        """Calcula os dias úteis entre duas datas (segunda a sexta)"""
        if data_inicio is None:
            data_inicio = self.data_inicio
        if data_fim is None:
            data_fim = self.data_fim

        dias_uteis = 0
        data_atual = data_inicio

        while data_atual <= data_fim:
            # Segunda=0, Terça=1... Domingo=6
            if data_atual.weekday() < 5:  # Segunda a sexta
                dias_uteis += 1
            data_atual += timedelta(days=1)

        return dias_uteis

    def calcular_consumos(self):
        """Calcula os consumos individuais de cada categoria"""
        # Cálculo dos dias úteis no período completo (para a casa)
        dias_uteis_periodo_completo = self.obter_dias_uteis_periodo()

        # Consumo do ar-condicionado no período
        consumo_ac_periodo = self.consumo_atual_ac - self.consumo_anterior_ac

        # Consumo dos ventiladores por dia
        consumo_ventiladores_dia = (
            (self.POTENCIA_VENTILADOR_60W * self.QTD_VENTILADORES_60W +
             self.POTENCIA_VENTILADOR_140W * self.QTD_VENTILADORES_140W) * self.HORAS_VENTILADORES
        )

        # Calcular período de uso dos ventiladores
        if self.meninos_ferias and self.data_inicio_ferias:
            # Se entraram de férias, usar apenas até a data das férias
            data_fim_ventiladores = min(
                self.data_inicio_ferias - timedelta(days=1), self.data_fim)
            dias_uteis_ventiladores = self.obter_dias_uteis_periodo(
                self.data_inicio, data_fim_ventiladores)
        else:
            # Período completo
            dias_uteis_ventiladores = dias_uteis_periodo_completo

        # Consumo dos ventiladores no período calculado
        consumo_ventiladores_periodo = consumo_ventiladores_dia * dias_uteis_ventiladores

        # Consumo da casa (restante)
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
        """Calcula os valores a serem pagos por cada pessoa"""
        consumos = self.calcular_consumos()

        # Preço por kWh
        preco_por_kwh = self.valor_total / self.consumo_total_kwh

        # Valores a pagar por categoria
        valor_ac = consumos['consumo_ac'] * preco_por_kwh
        valor_ventiladores = consumos['consumo_ventiladores'] * preco_por_kwh
        valor_casa = consumos['consumo_casa'] * preco_por_kwh
        valor_casa_por_pessoa = valor_casa / 5  # Sempre dividido por 5

        # Divisão final
        valor_casal = valor_ac + (2 * valor_casa_por_pessoa)  # Jean e Karielly
        valor_por_amigo = valor_casa_por_pessoa + \
            (valor_ventiladores / 3)  # Cada um dos 3 amigos

        return {
            'preco_por_kwh': preco_por_kwh,
            'valor_ac': valor_ac,
            'valor_ventiladores': valor_ventiladores,
            'valor_casa': valor_casa,
            'valor_casal': valor_casal,
            'valor_por_amigo': valor_por_amigo,
            'consumos': consumos
        }

    def gerar_relatorio_whatsapp(self):
        """Gera o relatório formatado para WhatsApp"""
        valores = self.calcular_valores()

        # Informações sobre férias
        info_ferias = ""
        if self.meninos_ferias and self.data_inicio_ferias_str:
            info_ferias = f"\n🌴 *Férias dos meninos a partir de:* {self.data_inicio_ferias_str}"

        resultado = f"""💡 *DIVISÃO DA CONTA DE ENERGIA* 💡

📅 *Período:* {self.data_inicio_str} a {self.data_fim_str}{info_ferias}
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
🌪️ Ventiladores: R$ {valores['valor_ventiladores']:.2f}
🏠 Casa (÷5): R$ {valores['valor_casa']:.2f}

💵 *QUANTO CADA UM PAGA:*
👥 *Jean e Karielly:* R$ {valores['valor_casal']:.2f}
👤 *Daniel:* R$ {valores['valor_por_amigo']:.2f}
👤 *Francinaldo:* R$ {valores['valor_por_amigo']:.2f}
👤 *Luciano:* R$ {valores['valor_por_amigo']:.2f}

✅ *Verificação:* R$ {valores['valor_casal'] + (3 * valores['valor_por_amigo']):.2f}"""

        return resultado

    def exibir_relatorio(self):
        """Exibe o relatório completo no terminal"""
        print("=== DIVISOR DE CONTA DE ENERGIA ===\n")

        resultado = self.gerar_relatorio_whatsapp()
        print(resultado)


def main():
    """Função principal para executar o divisor"""

    divisor = DivisorEnergia(
        valor_total=245.10,
        consumo_total_kwh=172,
        consumo_anterior_ac=312.59,
        consumo_atual_ac=405.78,
        data_inicio_str="26/12/2025",
        data_fim_str="26/01/2026",
        meninos_ferias=False,
        data_inicio_ferias_str=None
    )

    divisor.exibir_relatorio()


if __name__ == "__main__":
    main()

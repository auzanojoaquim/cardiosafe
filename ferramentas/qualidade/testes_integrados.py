"""
Testes integrados para o sistema CardioSafe Plus
"""

import pytest
import asyncio
from datetime import datetime, timedelta, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import Mock, patch

from backend.aplicacao.nucleo.base_dados import Base
from backend.aplicacao.modelos.modelos_usuario import Usuario, PerfilSaude
from backend.aplicacao.modelos.modelos_saude import MedicaoSaude, Medicamento
from backend.aplicacao.servicos.servico_medicoes import ServicoMedicoes
from backend.aplicacao.servicos.servico_medicamentos import ServicoMedicamentos


class TestServicoMedicoes:
    """Testes para o serviço de medições"""
    
    @pytest.fixture
    def setup_database(self):
        """Configura banco de dados em memória para testes"""
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        yield session
        
        session.close()
    
    @pytest.fixture
    def usuario_teste(self, setup_database):
        """Cria usuário de teste"""
        session = setup_database
        
        usuario = Usuario(
            email="teste@cardiosafe.com",
            senha_hash="hash_teste",
            nome_completo="Usuário Teste",
            tipo_conta="paciente",
            ativo=True
        )
        
        session.add(usuario)
        session.commit()
        
        return usuario
    
    def test_registrar_medicao_pressao(self, setup_database, usuario_teste):
        """Testa registro de medição de pressão arterial"""
        session = setup_database
        servico = ServicoMedicoes(session)
        
        dados_medicao = {
            'tipo_medicao': 'pressao_arterial',
            'pressao_sistolica': 125,
            'pressao_diastolica': 82,
            'frequencia_cardiaca_bpm': 78,
            'observacoes': 'Teste de medição'
        }
        
        medicao = servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
        
        assert medicao is not None
        assert medicao.tipo_medicao == 'pressao_arterial'
        assert medicao.pressao_sistolica == 125
        assert medicao.pressao_diastolica == 82
        assert medicao.frequencia_cardiaca_bpm == 78
        assert medicao.classificacao_pressao == 'normal'
    
    def test_registrar_medicao_glicemia(self, setup_database, usuario_teste):
        """Testa registro de medição de glicemia"""
        session = setup_database
        servico = ServicoMedicoes(session)
        
        dados_medicao = {
            'tipo_medicao': 'glicemia',
            'glicemia_jejum_mg_dl': 110,
            'observacoes': 'Glicemia em jejum'
        }
        
        medicao = servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
        
        assert medicao is not None
        assert medicao.tipo_medicao == 'glicemia'
        assert medicao.glicemia_jejum_mg_dl == 110
    
    def test_validar_pressao_invalida(self, setup_database, usuario_teste):
        """Testa validação de pressão arterial inválida"""
        session = setup_database
        servico = ServicoMedicoes(session)
        
        dados_medicao = {
            'tipo_medicao': 'pressao_arterial',
            'pressao_sistolica': 400,  # Valor inválido
            'pressao_diastolica': 200   # Valor inválido
        }
        
        with pytest.raises(ValueError):
            servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
    
    def test_obter_estatisticas_usuario(self, setup_database, usuario_teste):
        """Testa obtenção de estatísticas do usuário"""
        session = setup_database
        servico = ServicoMedicoes(session)
        
        # Registrar algumas medições
        for i in range(5):
            dados_medicao = {
                'tipo_medicao': 'pressao_arterial',
                'pressao_sistolica': 120 + i,
                'pressao_diastolica': 80 + i,
                'data_hora_medicao': datetime.utcnow() - timedelta(days=i)
            }
            servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
        
        estatisticas = servico.obter_estatisticas_usuario(
            str(usuario_teste.id),
            periodo_dias=7
        )
        
        assert estatisticas is not None
        assert estatisticas['total_medicoes'] >= 5
        assert 'tipos_medicao' in estatisticas
        assert 'pressao_arterial' in estatisticas['tipos_medicao']
    
    @patch('backend.aplicacao.servicos.servico_medicoes.ServicoAlertas')
    def test_gerar_alerta_pressao_alta(self, mock_servico_alertas, setup_database, usuario_teste):
        """Testa geração de alerta para pressão alta"""
        session = setup_database
        
        # Mock do serviço de alertas
        mock_instance = Mock()
        mock_servico_alertas.return_value = mock_instance
        
        servico = ServicoMedicoes(session)
        
        dados_medicao = {
            'tipo_medicao': 'pressao_arterial',
            'pressao_sistolica': 180,  # Crise hipertensiva
            'pressao_diastolica': 120
        }
        
        medicao = servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
        
        # Verificar se o alerta foi criado
        assert medicao.classificacao_pressao == 'crise_hipertensiva'
        mock_instance.criar_alerta.assert_called_once()


class TestServicoMedicamentos:
    """Testes para o serviço de medicamentos"""
    
    @pytest.fixture
    def setup_database(self):
        """Configura banco de dados em memória para testes"""
        engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        yield session
        
        session.close()
    
    @pytest.fixture
    def usuario_teste(self, setup_database):
        """Cria usuário de teste"""
        session = setup_database
        
        usuario = Usuario(
            email="teste@cardiosafe.com",
            senha_hash="hash_teste",
            nome_completo="Usuário Teste",
            tipo_conta="paciente",
            ativo=True
        )
        
        session.add(usuario)
        session.commit()
        
        return usuario
    
    def test_criar_medicamento(self, setup_database, usuario_teste):
        """Testa criação de medicamento"""
        session = setup_database
        servico = ServicoMedicamentos(session)
        
        dados_medicamento = {
            'nome_medicamento': 'Losartana 50mg',
            'dosagem': '1 comprimido',
            'data_inicio': date.today(),
            'via_administracao': 'oral',
            'frequencia_diaria': 1,
            'horarios_administracao': ['08:00:00'],
            'estoque_atual': 30,
            'estoque_minimo': 10
        }
        
        medicamento = servico.criar_medicamento(
            str(usuario_teste.id),
            dados_medicamento
        )
        
        assert medicamento is not None
        assert medicamento.nome_medicamento == 'Losartana 50mg'
        assert medicamento.dosagem == '1 comprimido'
        assert medicamento.ativo == True
        assert medicamento.em_uso == True
        assert medicamento.proxima_administracao is not None
    
    def test_registrar_administracao(self, setup_database, usuario_teste):
        """Testa registro de administração de medicamento"""
        session = setup_database
        servico = ServicoMedicamentos(session)
        
        # Primeiro criar o medicamento
        dados_medicamento = {
            'nome_medicamento': 'Metformina 850mg',
            'dosagem': '1 comprimido',
            'data_inicio': date.today(),
            'horarios_administracao': ['08:00:00', '20:00:00'],
            'estoque_atual': 30
        }
        
        medicamento = servico.criar_medicamento(
            str(usuario_teste.id),
            dados_medicamento
        )
        
        # Registrar administração
        dados_administracao = {
            'data_hora_administracao': datetime.now().replace(hour=8, minute=0, second=0),
            'dose_administrada': '1 comprimido'
        }
        
        registro = servico.registrar_administracao(
            str(usuario_teste.id),
            str(medicamento.id),
            dados_administracao
        )
        
        assert registro is not None
        assert registro.medicamento_id == medicamento.id
        assert registro.dose_administrada == '1 comprimido'
        
        # Verificar se estoque foi reduzido
        medicamento_atualizado = session.query(Medicamento).get(medicamento.id)
        assert medicamento_atualizado.estoque_atual == 29
    
    def test_calcular_aderencia(self, setup_database, usuario_teste):
        """Testa cálculo de aderência ao medicamento"""
        session = setup_database
        servico = ServicoMedicamentos(session)
        
        # Criar medicamento com horários
        dados_medicamento = {
            'nome_medicamento': 'Teste Aderência',
            'dosagem': '1 comprimido',
            'data_inicio': date.today() - timedelta(days=30),
            'horarios_administracao': ['08:00:00'],
            'frequencia_diaria': 1
        }
        
        medicamento = servico.criar_medicamento(
            str(usuario_teste.id),
            dados_medicamento
        )
        
        # Registrar algumas administrações
        for i in range(20):
            dados_administracao = {
                'data_hora_administracao': datetime.now() - timedelta(days=i),
                'dose_administrada': '1 comprimido'
            }
            
            servico.registrar_administracao(
                str(usuario_teste.id),
                str(medicamento.id),
                dados_administracao
            )
        
        # Calcular aderência
        aderencia = servico.calcular_aderencia_medicamento(
            str(medicamento.id),
            periodo_dias=30
        )
        
        assert aderencia is not None
        assert 'aderencia_percentual' in aderencia
        assert aderencia['aderencia_percentual'] > 0
        assert aderencia['classificacao'] in [
            'excelente', 'boa', 'regular', 'baixa', 'muito_baixa'
        ]
    
    def test_verificar_interacoes(self, setup_database, usuario_teste):
        """Testa verificação de interações medicamentosas"""
        session = setup_database
        servico = ServicoMedicamentos(session)
        
        # Criar medicamento existente
        dados_existente = {
            'nome_medicamento': 'Warfarina 5mg',
            'principio_ativo': 'warfarin',
            'dosagem': '1 comprimido',
            'data_inicio': date.today()
        }
        
        servico.criar_medicamento(
            str(usuario_teste.id),
            dados_existente
        )
        
        # Verificar interação com novo medicamento
        novo_medicamento = {
            'nome_medicamento': 'Aspirina 100mg',
            'principio_ativo': 'aspirin'
        }
        
        interacoes = servico.verificar_interacoes_medicamentosas(
            str(usuario_teste.id),
            novo_medicamento
        )
        
        assert isinstance(interacoes, list)
        # Pode ou não encontrar interações dependendo do banco de dados


@pytest.mark.asyncio
class TestAPIEndpoints:
    """Testes para endpoints da API"""
    
    @pytest.fixture
    def client(self):
        """Configura cliente de teste FastAPI"""
        from fastapi.testclient import TestClient
        from backend.aplicacao.api.main import app
        
        client = TestClient(app)
        yield client
    
    def test_health_check(self, client):
        """Testa endpoint de health check"""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_documentacao_disponivel(self, client):
        """Testa disponibilidade da documentação"""
        response = client.get("/docs")
        assert response.status_code == 200
    
    def test_endpoints_autenticados(self, client):
        """Testa que endpoints autenticados exigem token"""
        endpoints_autenticados = [
            "/api/usuarios/perfil",
            "/api/medicoes",
            "/api/alertas"
        ]
        
        for endpoint in endpoints_autenticados:
            response = client.get(endpoint)
            assert response.status_code == 401  # Não autorizado


class TestPerformance:
    """Testes de performance"""
    
    def test_calculo_imc_performance(self):
        """Testa performance do cálculo de IMC"""
        import time
        
        from backend.aplicacao.modelos.modelos_saude import MedicaoSaude
        
        start_time = time.time()
        
        # Testar 1000 cálculos
        for i in range(1000):
            medicao = MedicaoSaude(
                peso_kg=70 + (i % 30),
                altura_cm=170 + (i % 10)
            )
            medicao.calcular_imc()
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Deve executar em menos de 0.5 segundos
        assert execution_time < 0.5
    
    def test_consulta_banco_performance(self, setup_database, usuario_teste):
        """Testa performance de consultas ao banco"""
        import time
        
        session = setup_database
        servico = ServicoMedicoes(session)
        
        # Inserir 100 medições
        for i in range(100):
            dados_medicao = {
                'tipo_medicao': 'pressao_arterial',
                'pressao_sistolica': 120 + (i % 20),
                'pressao_diastolica': 80 + (i % 15),
                'data_hora_medicao': datetime.utcnow() - timedelta(hours=i)
            }
            servico.registrar_medicao(dados_medicao, str(usuario_teste.id))
        
        # Testar consulta com filtros
        start_time = time.time()
        
        medicoes, total = servico.obter_medicoes_usuario(
            str(usuario_teste.id),
            limite=50,
            pagina=1
        )
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Consulta deve ser rápida (< 0.1 segundos)
        assert execution_time < 0.1
        assert len(medicoes) == 50
        assert total == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
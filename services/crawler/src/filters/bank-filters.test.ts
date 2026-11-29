import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { titleFilter } from './bank-filters';
import type { Article } from '../interface/Article';

describe('titleFilter', () => {
    const makeArticle = (title: string, url = 'https://exemplo.com/noticia'): Article => ({
        title,
        url,
        source: 'https://exemplo.com/',
        collectedAt: new Date('2026-01-01T00:00:00.000Z'),
    });

    it('deve manter artigos que contenham palavras-chave de bancos, reguladores ou indicadores', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Itaú anuncia novo programa de crédito rural', 'https://exemplo.com/1'),
            makeArticle('Bacen mantém taxa Selic em reunião', 'https://exemplo.com/2'),
            makeArticle('Receita de bolo de cenoura simples', 'https://exemplo.com/3'),
            makeArticle('Inadimplência recua no trimestre', 'https://exemplo.com/4'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 3);
        assert.deepEqual(
            result.map((a) => a.url),
            ['https://exemplo.com/1', 'https://exemplo.com/2', 'https://exemplo.com/4']
        );
    });

    it('deve fazer correspondência case-insensitive', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('NUBANK ATINGE MARCA HISTÓRICA'),
            makeArticle('novas regras do pix entram em vigor'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 2);
    });

    it('deve retornar lista vazia quando nenhum artigo corresponde ou entrada é vazia', () => {
        // Arrange
        const unrelated: Article[] = [
            makeArticle('Previsão do tempo para o fim de semana'),
            makeArticle(''),
        ];

        // Act
        const resultUnrelated = titleFilter(unrelated);
        const resultEmpty = titleFilter([]);

        // Assert
        assert.deepEqual(resultUnrelated, []);
        assert.deepEqual(resultEmpty, []);
    });

    it('não deve gerar falso positivo por substring parcial (ex.: "megapixels" contendo "pix")', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Novo smartphone traz câmera de 200 megapixels'),
            makeArticle('Câmera de 200 megapíxels chega ao mercado'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.deepEqual(result, []);
    });

    it('deve encontrar palavras-chave acentuadas quando o título estiver sem acentos', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Itau amplia oferta de credito imobiliario', 'https://exemplo.com/1'),
            makeArticle('Inflacao e inadimplencia preocupam instituicoes financeiras', 'https://exemplo.com/2'),
            makeArticle('Caixa Economica Federal reduz taxa do emprestimo consignado', 'https://exemplo.com/3'),
            makeArticle('Empresa entra em recuperacao judicial apos crise', 'https://exemplo.com/4'),
            makeArticle('Conselho Monetario Nacional discute regulacao bancaria', 'https://exemplo.com/5'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 5);
    });

    it('deve ignorar acentos em caixa alta, pontuação adjacente e normalização NFD no título', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('CRÉDITO: oferta sobe no trimestre', 'https://exemplo.com/1'),
            makeArticle('Novo alerta sobre (inflação) no país!', 'https://exemplo.com/2'),
            makeArticle('Banco anuncia liquidação extrajudicial'.normalize('NFD'), 'https://exemplo.com/3'),
            makeArticle('PÍX bate recorde de transações diárias', 'https://exemplo.com/4'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 4);
    });

    it('RN-38: deve aceitar todas as variações de forma listadas (banco/bancos/bancário/bancária/bancários/bancárias) ignorando acentos e maiúsculas', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Novo banco digital entra em operação', 'https://exemplo.com/1'),
            makeArticle('Bancos revisam projeções para o ano', 'https://exemplo.com/2'),
            makeArticle('Setor bancário registra alta no trimestre', 'https://exemplo.com/3'),
            makeArticle('Regulação bancaria entra em consulta pública', 'https://exemplo.com/4'),
            makeArticle('Serviços BANCÁRIOS ganham novas regras', 'https://exemplo.com/5'),
            makeArticle('Tarifas bancarias caem após mudança', 'https://exemplo.com/6'),
            makeArticle('Fintech lança nova linha de empréstimos e financiamentos', 'https://exemplo.com/7'),
            makeArticle('Instituicao financeira amplia atendimento', 'https://exemplo.com/8'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 8);
    });

    it('RN-38: deve exigir palavra inteira para variações de forma e evitar falsos positivos parciais', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Torcida lota arquibancada na final do campeonato', 'https://exemplo.com/1'),
            makeArticle('Empresa evita bancarrota após acordo com fornecedores', 'https://exemplo.com/2'),
            makeArticle('Artesão restaura banquinho de madeira antigo', 'https://exemplo.com/3'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.deepEqual(result, []);
    });

    it('RN-38: deve aprovar na triagem títulos com "banco de dados" ou "banco de horas" por conterem a palavra inteira "banco"', () => {
        // Arrange
        const articles: Article[] = [
            makeArticle('Vazamento expõe banco de dados de empresa de tecnologia', 'https://exemplo.com/1'),
            makeArticle('Nova regra trabalhista altera banco de horas', 'https://exemplo.com/2'),
        ];

        // Act
        const result = titleFilter(articles);

        // Assert
        assert.equal(result.length, 2);
    });
});

import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { detectBanks } from './bank-detector';
import type { Bank } from '../interface/Banks';

describe('detectBanks', () => {
    it('RN-02: não deve contar termos ambíguos sozinhos (Inter, Caixa, BB, Nu)', () => {
        // Arrange
        const text = 'O Inter venceu fora de casa; a Caixa de papelão caiu; o BB não comentou; e o Nu foi citado sem contexto.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.deepEqual(result, []);
    });

    it('RN-02: deve detectar termos específicos correspondentes aos bancos canônicos', () => {
        // Arrange
        const text = 'Banco Inter, Caixa Econômica, Banco do Brasil e Nu Holdings divulgaram balanço.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Banco do Brasil', occurrences: 1 },
            { bank: 'Caixa Econômica Federal', occurrences: 1 },
            { bank: 'Nubank', occurrences: 1 },
            { bank: 'Banco Inter', occurrences: 1 },
        ]);
    });

    it('RN-14: deve ignorar maiúsculas e acentos e exigir palavra inteira', () => {
        // Arrange
        const validText = 'itau e CAIXA ECONOMICA lideram ranking; SANTANDER tambem avanca.';
        const partialText = 'Bradescard, Itaúba, Nubankzinho e Santanderes não devem casar.';

        // Act
        const validResult = detectBanks(validText);
        const partialResult = detectBanks(partialText);

        // Assert
        assert.deepEqual(validResult, [
            { bank: 'Itaú', occurrences: 1 },
            { bank: 'Santander', occurrences: 1 },
            { bank: 'Caixa Econômica Federal', occurrences: 1 },
        ]);
        assert.deepEqual(partialResult, []);
    });

    it('RN-15: deve retornar uma única entrada por banco mesmo com múltiplas repetições ou termos sobrepostos', () => {
        // Arrange
        const text = 'Itaú Unibanco anuncia resultado. O Itaú cresceu, e o Banco Itaú superou metas do próprio Itaú.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.equal(result.length, 1);
        assert.deepEqual(result[0], { bank: 'Itaú', occurrences: 4 });
    });

    it('RN-16: deve contar cada banco quando um artigo cita vários bancos', () => {
        // Arrange
        const text = 'Bradesco, Itaú, Nubank e BTG Pactual disputam clientes de alta renda.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Bradesco', occurrences: 1 },
            { bank: 'Itaú', occurrences: 1 },
            { bank: 'BTG Pactual', occurrences: 1 },
            { bank: 'Nubank', occurrences: 1 },
        ]);
    });

    it('RN-18: deve contar marcas e subsidiárias apenas quando listadas nos termos do banco', () => {
        // Arrange
        const text = 'Itaú Unibanco e Nu Pagamentos cresceram, enquanto a Bradescard lançou campanha.';
        const customBanks: Bank[] = [
            { name: 'Bradesco', terms: ['Bradesco', 'Bradescard'] },
        ];

        // Act
        const defaultResult = detectBanks(text);
        const customResult = detectBanks(text, customBanks);

        // Assert
        assert.deepEqual(defaultResult, [
            { bank: 'Itaú', occurrences: 1 },
            { bank: 'Nubank', occurrences: 1 },
        ]);
        assert.deepEqual(customResult, [
            { bank: 'Bradesco', occurrences: 1 },
        ]);
    });

    it('RN-39: não deve contar termos de triagem que não são bancos (reguladores, indicadores e expressões do setor)', () => {
        // Arrange
        const text =
            'Banco Central, Bacen, Copom, CMN, CVM, Conselho Monetário Nacional, FGC e Febraban ' +
            'discutem Pix, Selic, juros, inflação, crédito, fintechs, bancos, setor bancário, ' +
            'banco de dados e banco de horas.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.deepEqual(result, []);
    });

    it('RN-45: deve registrar o número exato de aparições por banco sem armazenar o texto original', () => {
        // Arrange
        const text = 'Nubank, Nubank e Nu Pagamentos; além disso, Bradesco e Banco Bradesco aparecem no texto.';

        // Act
        const result = detectBanks(text);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Bradesco', occurrences: 2 },
            { bank: 'Nubank', occurrences: 3 },
        ]);
        for (const match of result) {
            assert.deepEqual(Object.keys(match).sort(), ['bank', 'occurrences']);
        }
    });

    it('deve retornar lista vazia para texto vazio, apenas espaços ou apenas pontuação', () => {
        // Arrange
        const inputs = ['', '    ', '--- !!! ...'];

        // Act
        const results = inputs.map((input) => detectBanks(input));

        // Assert
        assert.deepEqual(results, [[], [], []]);
    });
});

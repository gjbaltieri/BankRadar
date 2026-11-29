import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { normalizeText } from './normalize-text';

describe('normalizeText', () => {
    it('deve remover todos os acentos e cedilha em letras minúsculas', () => {
        // Arrange
        const input = 'áàâãéêíóôõúüç';

        // Act
        const result = normalizeText(input);

        // Assert
        assert.equal(result, 'aaaaeeiooouuc');
    });

    it('deve converter maiúsculas acentuadas para minúsculas sem acento', () => {
        // Arrange
        const input = 'ITAÚ, CAIXA ECONÔMICA FEDERAL E INFLAÇÃO';

        // Act
        const result = normalizeText(input);

        // Assert
        assert.equal(result, 'itau caixa economica federal e inflacao');
    });

    it('deve produzir o mesmo resultado para strings Unicode em NFC e NFD', () => {
        // Arrange
        const nfc = 'Crédito e recuperação judicial'.normalize('NFC');
        const nfd = 'Crédito e recuperação judicial'.normalize('NFD');

        // Act
        const resultNfc = normalizeText(nfc);
        const resultNfd = normalizeText(nfd);

        // Assert
        assert.equal(resultNfc, 'credito e recuperacao judicial');
        assert.equal(resultNfd, resultNfc);
    });

    it('deve preservar números e substituir pontuação e múltiplos espaços por um único espaço', () => {
        // Arrange
        const input = '  C6 Bank: taxa de juros sobe 1,5% — IPCA-15!  ';

        // Act
        const result = normalizeText(input);

        // Assert
        assert.equal(result, 'c6 bank taxa de juros sobe 1 5 ipca 15');
    });

    it('deve retornar string vazia para entradas vazias, só com espaços ou só com pontuação', () => {
        // Arrange
        const inputs = ['', '     ', '--- !!! ...', '\u0301\u0303\u0327'];

        // Act
        const results = inputs.map((text) => normalizeText(text));

        // Assert
        assert.deepEqual(results, ['', '', '', '']);
    });
});

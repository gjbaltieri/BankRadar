import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeArticleMentions } from './analyze-article-mentions';

describe('analyzeArticleMentions', () => {
    it('RN-17: deve marcar banco citado apenas no título como destaque com bodyOccurrences igual a 0', () => {
        // Arrange
        const title = 'Itaú anuncia expansão de crédito imobiliário';
        const body = 'O mercado financeiro reagiu positivamente ao anúncio do setor.';

        // Act
        const result = analyzeArticleMentions(title, body);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Itaú', level: 'destaque', bodyOccurrences: 0 },
        ]);
    });

    it('RN-43: deve retornar apenas os destaques do título com bodyOccurrences 0 quando o corpo for indisponível (null)', () => {
        // Arrange
        const title = 'Bradesco e Nubank lideram crescimento no trimestre';

        // Act
        const result = analyzeArticleMentions(title, null);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Bradesco', level: 'destaque', bodyOccurrences: 0 },
            { bank: 'Nubank', level: 'destaque', bodyOccurrences: 0 },
        ]);
    });

    it('RN-44: deve marcar banco citado apenas no corpo como citacao', () => {
        // Arrange
        const title = 'Bancos sofrem instabilidade no Pix, entenda';
        const body = 'Clientes do Itaú relataram lentidão. O Itaú e o Nubank informaram que o serviço foi normalizado.';

        // Act
        const result = analyzeArticleMentions(title, body);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Itaú', level: 'citacao', bodyOccurrences: 2 },
            { bank: 'Nubank', level: 'citacao', bodyOccurrences: 1 },
        ]);
    });

    it('RN-44: deve manter como destaque sem duplicar quando o banco aparece no título e no corpo, registrando as ocorrências do corpo', () => {
        // Arrange
        const title = 'Itaú amplia oferta de financiamento';
        const body = 'O Itaú informou que o Itaú Unibanco superou metas do Banco Itaú, enquanto o Santander manteve as taxas.';

        // Act
        const result = analyzeArticleMentions(title, body);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Itaú', level: 'destaque', bodyOccurrences: 3 },
            { bank: 'Santander', level: 'citacao', bodyOccurrences: 1 },
        ]);
    });

    it('RN-45: deve guardar nível e número exato de aparições no corpo sem incluir o texto original', () => {
        // Arrange
        const title = 'Nubank divulga balanço anual';
        const body = 'O Nubank cresceu no ano. Segundo o Nu Pagamentos, a base de clientes aumentou.';

        // Act
        const result = analyzeArticleMentions(title, body);

        // Assert
        assert.deepEqual(result, [
            { bank: 'Nubank', level: 'destaque', bodyOccurrences: 2 },
        ]);
        for (const mention of result) {
            assert.deepEqual(Object.keys(mention).sort(), ['bank', 'bodyOccurrences', 'level']);
        }
    });

    it('deve retornar lista vazia quando nem título nem corpo citarem bancos', () => {
        // Arrange
        const title = 'Banco de dados de empresas cresce com uso de IA';
        const body = 'O setor de tecnologia avançou sem citar instituições financeiras.';

        // Act
        const withBody = analyzeArticleMentions(title, body);
        const withoutBody = analyzeArticleMentions(title, null);

        // Assert
        assert.deepEqual(withBody, []);
        assert.deepEqual(withoutBody, []);
    });
});

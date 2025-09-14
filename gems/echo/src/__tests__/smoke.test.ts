test('smoke modules', async () => {
  const prod = await import('../producer');
  const cons = await import('../consumer');
  expect(prod).toBeDefined();
  expect(cons).toBeDefined();
});

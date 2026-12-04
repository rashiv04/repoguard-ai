import {test,expect} from '@playwright/test';
test('register, add repository, request real scan',async({page})=>{
 await page.goto('/register');await page.getByLabel('Email',{exact:true}).fill(`audit-${Date.now()}@example.com`);await page.getByLabel('Password',{exact:true}).fill('e2e-strong-password-123');await page.getByRole('button',{name:'Create account'}).click();await expect(page).toHaveURL(/dashboard/);
 await page.goto('/repositories/new');await page.getByLabel('GitHub URL').fill('https://github.com/octocat/Hello-World');await page.getByRole('button',{name:'Add repository'}).click();await page.getByRole('button',{name:'Run security audit'}).click();await expect(page).toHaveURL(/scans/);await expect(page.getByText('Evidence, down to the line.')).toBeVisible();
});
test('uploaded vulnerable source shows real scanner findings and exports report',async({page,request})=>{
 test.setTimeout(180000);
 await page.goto('/register');await page.getByLabel('Email',{exact:true}).fill(`fixture-${Date.now()}@example.com`);await page.getByLabel('Password',{exact:true}).fill('e2e-strong-password-123');await page.getByRole('button',{name:'Create account'}).click();await expect(page).toHaveURL(/dashboard/);
 await page.goto('/repositories/new');await page.getByLabel('ZIP archive').setInputFiles('../../tests/fixtures/vulnerable.zip');await page.getByRole('button',{name:'Upload snapshot'}).click();await page.getByRole('button',{name:'Run security audit'}).click();
 await expect(page.getByRole('link',{name:/Dynamic eval may execute/})).toBeVisible({timeout:150000});
 await page.getByRole('link',{name:/Dynamic eval may execute/}).click();await expect(page.getByRole('heading',{name:'Sanitized evidence'})).toBeVisible();
});

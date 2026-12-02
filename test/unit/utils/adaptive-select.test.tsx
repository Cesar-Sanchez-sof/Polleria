// @vitest-environment jsdom
import {afterEach,describe,expect,it,vi} from 'vitest';
import {cleanup,render,fireEvent,screen,waitFor} from '@testing-library/react';
import {AdaptiveSelect} from '@/components/ui/searchable-select';
import {Select,SelectTrigger,SelectValue,SelectContent,SelectItem} from '@/components/ui/select';
import {NativeSelect,NativeSelectOption,NativeSelectOptGroup} from '@/components/ui/native-select';
afterEach(cleanup);
const opts=['Lima','Cusco','Piura','Tacna','Ica','Arequipa'];
describe('Selects adaptativos',()=>{
 it('cinco opciones conservan select nativo',()=>{const {container}=render(<AdaptiveSelect>{opts.slice(0,5).map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);expect(container.querySelector('select')?.getAttribute('aria-hidden')).toBeNull();expect(screen.queryByRole('button')).toBeNull();});
 it('seis opciones permiten buscar y seleccionar enviando evento real y FormData',async()=>{
 const changed=vi.fn();const {container}=render(<form><AdaptiveSelect name="city" aria-label="Ciudad" onChange={changed}>{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect></form>);
 fireEvent.click(screen.getByRole('combobox'));
 const input=await screen.findByPlaceholderText('Buscar…');fireEvent.change(input,{target:{value:'areq'}});
 await waitFor(()=>expect(screen.queryByRole('option',{name:'Cusco'})).toBeNull());
 fireEvent.click(screen.getByRole('option',{name:'Arequipa'}));
 expect(changed).toHaveBeenCalledOnce();expect(new FormData(container.querySelector('form')!).get('city')).toBe('Arequipa');
 });
 it('NativeSelect cuenta opciones agrupadas',()=>{render(<NativeSelect><NativeSelectOptGroup label="Ciudades">{opts.map(v=><NativeSelectOption key={v}>{v}</NativeSelectOption>)}</NativeSelectOptGroup></NativeSelect>);expect(screen.getByRole('combobox').tagName).toBe('BUTTON');});
 it('Select compuesto conserva valor y activa búsqueda',async()=>{const change=vi.fn();render(<Select value="Lima" onValueChange={change}><SelectTrigger><SelectValue/></SelectTrigger><SelectContent>{opts.map(v=><SelectItem key={v} value={v}>{v}</SelectItem>)}</SelectContent></Select>);fireEvent.click(screen.getByRole('combobox'));fireEvent.change(await screen.findByPlaceholderText('Buscar…'),{target:{value:'Tacna'}});fireEvent.click(await screen.findByRole('option',{name:'Tacna'}));expect(change.mock.calls[0][0]).toBe('Tacna');});
});

describe('Selects: casos de regresión',()=>{
 it('sin coincidencias conserva la selección anterior',async()=>{const change=vi.fn();render(<AdaptiveSelect value="Lima" onChange={change}>{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);fireEvent.click(screen.getByRole('combobox'));fireEvent.change(await screen.findByPlaceholderText('Buscar…'),{target:{value:'zzzz'}});expect(await screen.findByText('Sin resultados')).toBeTruthy();expect(change).not.toHaveBeenCalled();});
 it('no abre un campo deshabilitado',()=>{render(<AdaptiveSelect disabled>{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);expect((screen.getByRole('combobox') as HTMLButtonElement).disabled).toBe(true);});
 it('preserva selección cuando baja de seis a cinco opciones',async()=>{const view=render(<AdaptiveSelect>{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);fireEvent.click(screen.getByRole('combobox'));fireEvent.click(await screen.findByRole('option',{name:'Cusco'}));view.rerender(<AdaptiveSelect>{opts.slice(0,5).map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);expect((screen.getByRole('combobox') as HTMLSelectElement).value).toBe('Cusco');});
 it('el formulario recupera el valor inicial al reiniciar',async()=>{const {container}=render(<form><AdaptiveSelect defaultValue="Piura" name="city">{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect></form>);fireEvent.click(screen.getByRole('combobox'));fireEvent.click(await screen.findByRole('option',{name:'Cusco'}));fireEvent.reset(container.querySelector('form')!);await waitFor(()=>expect(screen.getByRole('combobox').textContent).toContain('Piura'));});
 it('permite seleccionar por teclado',async()=>{const change=vi.fn();render(<AdaptiveSelect onChange={change}>{opts.map(v=><option key={v}>{v}</option>)}</AdaptiveSelect>);fireEvent.click(screen.getByRole('combobox'));const input=await screen.findByPlaceholderText('Buscar…');fireEvent.change(input,{target:{value:'Tacna'}});fireEvent.keyDown(input,{key:'ArrowDown'});fireEvent.keyDown(input,{key:'Enter'});await waitFor(()=>expect(change).toHaveBeenCalled());});
});

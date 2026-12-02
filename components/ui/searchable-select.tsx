"use client"
import * as React from "react"
import { Combobox } from "@base-ui/react/combobox"

export interface SearchOption { value: string; label: string; disabled?: boolean }
export function optionText(node: React.ReactNode): string {
 return React.Children.toArray(node).map(child => React.isValidElement<{children?: React.ReactNode}>(child) ? optionText(child.props.children) : typeof child === 'string' || typeof child === 'number' ? String(child) : '').join('');
}
export function SearchableSelect({options,value,defaultValue,onValueChange,id,name,disabled,required,className,placeholder,ariaLabel,ariaLabelledby}: {
 options: SearchOption[];value?: string | null;defaultValue?: string;onValueChange:(value:string,details:Combobox.Root.ChangeEventDetails)=>void;
 id?:string;name?:string;disabled?:boolean;required?:boolean;className?:string;placeholder?:string;ariaLabel?:string;ariaLabelledby?:string;
}) {
 return <Combobox.Root items={options.map(o=>o.value)} value={value} defaultValue={defaultValue} onValueChange={(v,details)=>{if(v!==null)onValueChange(v,details)}} itemToStringLabel={v=>options.find(o=>o.value===v)?.label??v} name={name} disabled={disabled} required={required} autoHighlight>
  <Combobox.Trigger id={id} aria-label={ariaLabel} aria-labelledby={ariaLabelledby} className={className??'flex h-9 w-full items-center justify-between rounded-md border border-input px-2.5 text-sm'}><Combobox.Value placeholder={placeholder??'Seleccionar…'}/> <span aria-hidden="true">⌄</span></Combobox.Trigger>
  <Combobox.Portal><Combobox.Positioner sideOffset={4} className="z-50"><Combobox.Popup className="w-(--anchor-width) min-w-48 rounded-md border bg-popover p-1 text-popover-foreground shadow-md">
   <Combobox.Input aria-label="Buscar opciones" placeholder="Buscar…" className="mb-1 h-9 w-full rounded border px-2 text-sm"/>
   <Combobox.Empty className="p-2 text-sm text-muted-foreground">Sin resultados</Combobox.Empty>
   <Combobox.List className="max-h-64 overflow-y-auto">{(v:string)=><Combobox.Item key={v} value={v} disabled={options.find(o=>o.value===v)?.disabled} className="cursor-default rounded px-2 py-1.5 text-sm data-highlighted:bg-accent data-disabled:opacity-50">{options.find(o=>o.value===v)?.label}<Combobox.ItemIndicator className="float-right">✓</Combobox.ItemIndicator></Combobox.Item>}</Combobox.List>
  </Combobox.Popup></Combobox.Positioner></Combobox.Portal>
 </Combobox.Root>
}

/** Preserve a native select for form submission, refs and native change events. */
export function AdaptiveSelect({children,ref,...props}:React.ComponentProps<'select'>) {
 const native=React.useRef<HTMLSelectElement>(null);
 const [selected,setSelected]=React.useState(String(props.defaultValue??''));
 React.useEffect(() => {
  const form = native.current?.form;
  const reset = () => setSelected(String(props.defaultValue ?? ''));
  form?.addEventListener('reset', reset);
  return () => form?.removeEventListener('reset', reset);
 }, [props.defaultValue]);
 const options:SearchOption[]=[];
 function visit(nodes:React.ReactNode,inheritedDisabled=false) {React.Children.forEach(nodes,node=>{
  if(!React.isValidElement<{value?:string|number;children?:React.ReactNode;disabled?:boolean;label?:string}>(node))return;
  if(node.type==='option')options.push({value:String(node.props.value??optionText(node.props.children)),label:node.props.label??optionText(node.props.children),disabled:inheritedDisabled||node.props.disabled});
  else visit(node.props.children,inheritedDisabled||!!node.props.disabled);
 });}
 visit(children);
 const searchable=options.filter(o=>o.value!=='').length>5 && !props.multiple && !props.size;
 return <>
  <select {...props} ref={el=>{native.current=el;if(typeof ref==='function')ref(el);else if(ref)ref.current=el;}} className={searchable?'sr-only':props.className} tabIndex={searchable?-1:props.tabIndex} aria-hidden={searchable||undefined} id={searchable?undefined:props.id} onChange={e=>{setSelected(e.target.value);props.onChange?.(e)}}>{children}</select>
  {searchable&&<SearchableSelect options={options} value={props.value!==undefined?String(props.value):selected||options[0]?.value} id={props.id} disabled={props.disabled} className={props.className} ariaLabel={props['aria-label']} ariaLabelledby={props['aria-labelledby']} onValueChange={v=>{if(native.current){native.current.value=v;native.current.dispatchEvent(new Event('change',{bubbles:true}));}}}/>}
 </>
}

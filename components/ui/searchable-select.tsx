"use client";
import * as React from "react";
import { Typeahead } from "@/components/shared/Typeahead";

export interface SearchOption {
  value: string;
  label: string;
  disabled?: boolean;
}
export function optionText(node: React.ReactNode): string {
  return React.Children.toArray(node)
    .map((child) =>
      React.isValidElement<{ children?: React.ReactNode }>(child)
        ? optionText(child.props.children)
        : typeof child === "string" || typeof child === "number"
          ? String(child)
          : "",
    )
    .join("");
}
/** Preserve a native select for form submission, refs and native change events. */
export function AdaptiveSelect({ children, ref, ...props }: React.ComponentProps<"select">) {
  const native = React.useRef<HTMLSelectElement>(null);
  const [selected, setSelected] = React.useState(String(props.defaultValue ?? ""));
  React.useEffect(() => {
    const form = native.current?.form;
    const reset = () => setSelected(String(props.defaultValue ?? ""));
    form?.addEventListener("reset", reset);
    return () => form?.removeEventListener("reset", reset);
  }, [props.defaultValue]);
  const options: SearchOption[] = [];
  function visit(nodes: React.ReactNode, inheritedDisabled = false) {
    React.Children.forEach(nodes, (node) => {
      if (
        !React.isValidElement<{
          value?: string | number;
          children?: React.ReactNode;
          disabled?: boolean;
          label?: string;
        }>(node)
      )
        return;
      if (node.type === "option")
        options.push({
          value: String(node.props.value ?? optionText(node.props.children)),
          label: node.props.label ?? optionText(node.props.children),
          disabled: inheritedDisabled || node.props.disabled,
        });
      else visit(node.props.children, inheritedDisabled || !!node.props.disabled);
    });
  }
  visit(children);
  const searchable = !props.multiple && !props.size;
  return (
    <>
      <select
        {...props}
        ref={(el) => {
          native.current = el;
          if (typeof ref === "function") ref(el);
          else if (ref) ref.current = el;
        }}
        className={searchable ? "sr-only" : props.className}
        tabIndex={searchable ? -1 : props.tabIndex}
        aria-hidden={searchable || undefined}
        id={searchable ? undefined : props.id}
        onChange={(e) => {
          setSelected(e.target.value);
          props.onChange?.(e);
        }}
      >
        {children}
      </select>
      {searchable && (
        <Typeahead
          items={options}
          value={
            props.value !== undefined ? String(props.value) : selected || options[0]?.value || ""
          }
          id={props.id}
          disabled={props.disabled}
          className={props.className ?? "w-full"}
          ariaLabel={props["aria-label"]}
          ariaLabelledby={props["aria-labelledby"]}
          clearable={false}
          placeholder="Seleccionar…"
          onValueChange={(v) => {
            if (v && native.current) {
              native.current.value = v;
              native.current.dispatchEvent(new Event("change", { bubbles: true }));
            }
          }}
        />
      )}
    </>
  );
}

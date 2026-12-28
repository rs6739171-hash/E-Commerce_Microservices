import { useState, type ReactNode } from "react";
import { ChevronDown } from "lucide-react";

interface AccordionItem {
  id: string;
  title: string;
  content: ReactNode;
}

export function Accordion({ items }: { items: AccordionItem[] }) {
  const [openId, setOpenId] = useState<string | null>(items[0]?.id ?? null);

  return (
    <div className="divide-y divide-[#E5E7EB] border-y border-[#E5E7EB]">
      {items.map((item) => {
        const isOpen = openId === item.id;
        return (
          <div key={item.id}>
            <button
              type="button"
              aria-expanded={isOpen}
              onClick={() => setOpenId(isOpen ? null : item.id)}
              className="flex w-full items-center justify-between py-3.5 text-left text-sm font-medium text-[#111827] hover:text-[#2F4F4F] cursor-pointer"
            >
              <span>{item.title}</span>
              <ChevronDown
                size={16}
                className={`text-[#6B7280] transition-transform duration-200 ${
                  isOpen ? "rotate-180" : ""
                }`}
              />
            </button>
            {isOpen && (
              <div className="pb-4 text-sm leading-relaxed text-[#6B7280]">
                {item.content}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

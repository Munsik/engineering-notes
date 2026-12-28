import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { tagKeys } from '../planning/article-tags.mjs';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        // 영역과 시리즈 개요는 제외합니다. 글의 필수 값과 한영 일치는 빌드에서 함께 검사합니다.
        tags: z.array(z.enum(tagKeys as [string, ...string[]])).min(1).max(3)
          .refine(keys => new Set(keys).size === keys.length, 'Duplicate article tag').optional(),
        measuredVersions: z.array(z.string().regex(/^\d+\.\d+\.\d+$/))
          .refine(versions => new Set(versions).size === versions.length, 'Duplicate measured version').optional(),
        lastReviewed: z.iso.date().optional(),
        // 영어 번역에만 씁니다. 번역할 때 기준으로 삼은 한국어 원본의 commit(src/lib/translation.mjs).
        translatedFrom: z.string().optional(),
        // 한국어 글의 경로만 적습니다. 번역도 같은 순서를 사용합니다.
        related: z.array(z.string().min(1)).max(3).refine((ids) => new Set(ids).size === ids.length).optional(),
      }),
    }),
  }),
  // 검색 결과 화면(Pagefind) 문구처럼 Starlight에 한국어 번역이 없는 UI 문자열입니다(src/content/i18n/ko.json).
  i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema() }),
};
